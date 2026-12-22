# -*- coding: utf-8 -*-
"""
Puente propio entre la página (Cotizador_ISAI.html) y Python.

app.py abre la página desde este servidor local (http://127.0.0.1:<puerto>/Cotizador_ISAI.html?clave=...)
y la página llama a Python con fetch('/api/<método>'). Así las pestañas Cotejos, Órdenes y SRE no
dependen del objeto window.pywebview que pywebview inyecta en la página (en algunas PC con el .exe
esa inyección no llega y las pestañas mostraban "solo funcionan dentro del programa de escritorio").
pywebview se sigue usando para la ventana y los diálogos de Windows.

Seguridad:
  - Solo escucha en 127.0.0.1 (no se puede abrir desde otra computadora).
  - Cada vez que abre el programa se genera una clave al azar que va en la dirección de la página;
    sin esa clave /api responde 403 (otra página web abierta en la PC no la conoce).
  - Se revisa el encabezado Host para evitar ataques de "DNS rebinding".
  - Solo se pueden llamar los métodos públicos de la API (los que no empiezan con "_").
  - El único archivo que sirve es el HTML del cotizador.
"""
from __future__ import annotations

import hmac
import json
import logging
import os
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Iterable, List, Optional
from urllib.parse import quote, unquote, urlsplit

log = logging.getLogger("cotizador.puente")

# Puerto fijo para que la página conserve lo guardado entre aperturas (nombre del usuario, etc.).
# Si está ocupado (por ejemplo, dos ventanas abiertas) se usa uno libre cualquiera.
PUERTO_PREFERIDO = 47116
TAMANO_MAXIMO = 50 * 1024 * 1024   # 50 MB por llamada es de sobra


def funciones_publicas(api: Any) -> List[str]:
    """Los métodos que la página puede llamar: los públicos (sin "_" al inicio)."""
    return sorted(n for n in dir(api) if not n.startswith("_") and callable(getattr(api, n)))


class _Servidor(ThreadingHTTPServer):
    daemon_threads = True
    # En Linux/Mac permite reabrir el puerto recién cerrado. En Windows NO se activa:
    # ahí permitiría que dos programas escuchen en el mismo puerto.
    allow_reuse_address = os.name != "nt"


class PuenteHttp:
    def __init__(self, api: Any, ruta_html: str, puertos: Iterable[int] = (PUERTO_PREFERIDO, 0)):
        self.api = api
        self.ruta_html = ruta_html
        self.nombre_html = os.path.basename(ruta_html)
        self.clave = secrets.token_urlsafe(24)
        self.permitidas = set(funciones_publicas(api))
        self._puertos = list(puertos)
        self.servidor: Optional[_Servidor] = None
        self.puerto: Optional[int] = None

    # ------------------------------------------------------------------ arranque
    def iniciar(self) -> str:
        """Arranca el servidor en un hilo y devuelve la dirección que debe abrir la ventana."""
        ultimo_error = None
        for p in self._puertos:
            try:
                self.servidor = _Servidor(("127.0.0.1", p), self._manejador())
                break
            except OSError as e:
                ultimo_error = e
                log.info("Puerto %s ocupado (%s); se intenta otro", p, e)
        if self.servidor is None:
            raise OSError(f"No se pudo abrir el servidor local: {ultimo_error}")
        self.puerto = self.servidor.server_address[1]
        hilo = threading.Thread(target=self.servidor.serve_forever, name="puente_http", daemon=True)
        hilo.start()
        log.info("Puente local en http://127.0.0.1:%s (%d funciones)", self.puerto, len(self.permitidas))
        return self.url()

    def url(self) -> str:
        return f"http://127.0.0.1:{self.puerto}/{quote(self.nombre_html)}?clave={self.clave}"

    def detener(self) -> None:
        if self.servidor is not None:
            self.servidor.shutdown()
            self.servidor.server_close()

    # ------------------------------------------------------------------ peticiones
    def _manejador(self):
        puente = self

        class Manejador(BaseHTTPRequestHandler):
            server_version = "CotizadorPuente"
            sys_version = ""

            def log_message(self, formato, *args):
                # La dirección se registra sin "?clave=..." para no dejar la clave en el archivo
                linea = (formato % args).replace(self.path, urlsplit(self.path).path)
                log.debug("%s - %s", self.address_string(), linea)

            def _responder(self, codigo: int, cuerpo: bytes, tipo: str = "application/json; charset=utf-8"):
                self.send_response(codigo)
                self.send_header("Content-Type", tipo)
                self.send_header("Content-Length", str(len(cuerpo)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(cuerpo)

            def _json(self, codigo: int, dato: Any):
                self._responder(codigo, json.dumps(dato, ensure_ascii=False, default=str).encode("utf-8"))

            def _host_valido(self) -> bool:
                host = (self.headers.get("Host") or "").strip().lower()
                return host in (f"127.0.0.1:{puente.puerto}", f"localhost:{puente.puerto}")

            def do_GET(self):
                if not self._host_valido():
                    return self._json(403, {"ok": False, "error": "Host no permitido"})
                ruta = unquote(urlsplit(self.path).path)
                if ruta in ("/", "/" + puente.nombre_html):
                    try:
                        with open(puente.ruta_html, "rb") as f:
                            html = f.read()
                    except OSError as e:
                        log.error("No se pudo leer el HTML %s: %s", puente.ruta_html, e)
                        return self._json(500, {"ok": False, "error": "No se encontró la página"})
                    return self._responder(200, html, "text/html; charset=utf-8")
                return self._json(404, {"ok": False, "error": "No existe"})

            def do_POST(self):
                if not self._host_valido():
                    return self._json(403, {"ok": False, "error": "Host no permitido"})
                if not hmac.compare_digest(self.headers.get("X-Clave", ""), puente.clave):
                    log.warning("Llamada rechazada: clave incorrecta (%s)", self.path)
                    return self._json(403, {"ok": False, "error": "Clave incorrecta"})
                ruta = urlsplit(self.path).path
                if not ruta.startswith("/api/"):
                    return self._json(404, {"ok": False, "error": "No existe"})
                metodo = unquote(ruta[len("/api/"):])
                if metodo not in puente.permitidas:
                    return self._json(404, {"ok": False, "error": f"Función desconocida: {metodo}"})
                try:
                    largo = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    largo = -1
                if not 0 <= largo <= TAMANO_MAXIMO:
                    return self._json(413, {"ok": False, "error": "Petición demasiado grande"})
                try:
                    args = json.loads(self.rfile.read(largo) or b"[]")
                    if not isinstance(args, list):
                        raise ValueError("se esperaba una lista de argumentos")
                except ValueError as e:
                    return self._json(400, {"ok": False, "error": f"Datos inválidos: {e}"})
                log.info("api %s", metodo)
                try:
                    resultado = getattr(puente.api, metodo)(*args)
                except Exception as e:  # el error se ve en la página y queda en el registro
                    log.exception("Error en %s", metodo)
                    return self._json(500, {"ok": False, "error": f"{type(e).__name__}: {e}"})
                return self._json(200, resultado)

        return Manejador
