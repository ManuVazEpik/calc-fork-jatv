# -*- coding: utf-8 -*-
"""
Motor de cálculo del Cotizador ISAI (JavaScript dentro de Cotizador_ISAI.html).

Se abre la página en Chromium y se llama a la función calcular() con casos cuyo
resultado ya se conoce. Tablas 2026: los casos de la sección 8 del README.
Tablas 2027: los mismos cortes de rango con los valores de 2027.
Si una tabla o una fórmula cambia por error, estas pruebas lo detectan.
"""
import pytest

pytestmark = pytest.mark.navegador

# [perfil, valor catastral, valor de operación, opciones, ISAI, derechos RPP, avalúo, total]
# None = ese dato no se revisa en el caso.
CASOS_2026 = [
    ("compraventa", 465580, 465580, {}, 6521.52, 1002, 0, 40095.28),
    ("compraventa", 465580.01, 465580.01, {}, 9782.28, 1503, 0, 43857.04),
    ("compraventa", 931158.01, 931158.01, {}, 27950.01, 5260.5, 0, 74670.20),
    ("compraventa", 1396737, 1396737, {}, 44959.01, 17568.6, 0, 113624.84),
    ("compraventa", 1396737.01, 1396737.01, {}, 51381.72, 20078.4, 6985.64, 129542.99),
    ("compraventa", 1706311, 1706311, {}, 65151.14, 20078.4, 8062.96, 147885.62),
    ("compraventa", 1706311.01, 1706311.01, {}, 81438.93, 25098, 8062.96, 169193.02),
    ("compraventa", 1e6, 3e6, {"jor": False}, 155322.32, 25098, 12565, 266676.68),
    ("adjudicacion", 2417272, 2417272, {}, 24395.59, 5019.6, 0, 97722.49),
    ("adjudicacion", 2417272.01, 2417272.01, {}, 73186.76, 15058.8, 0, 156552.86),
    ("adjudicacion", 2500000, 3200000, {}, 76017.05, 15058.8, 0, 166615.09),
    ("adjudicacion", 2843849, 2843849, {}, 87780.81, 15058.8, 0, 175088.23),
    ("adjudicacion", 2843849.01, 2843849.01, {}, 146301.35, 25098, 12021.59, 255669.56),
    ("adjudicacion", 1e6, 3e6, {"jor": False}, 155322.32, 25098, 12565, 266676.68),
    ("adjudicacion", 2e6, 3e6, {"ban": True, "cred": 1500000}, 19637.02, 10039.2, 0, 106907.92),
    ("compraventa", 1e6, 3e6, {"jor": False, "gdc": True}, None, None, 9085, 263196.68),
    ("adjudicacion", 2843849.01, 2843849.01, {"gdc": True}, None, None, 8722.73, 252370.70),
    ("adjudicacion", 2843849, 2843849, {"gdc": True}, None, None, 0, 175088.23),
]

CASOS_2027 = [
    ("compraventa", 483132, 483132, {}, 7109.84, 1039.6, 0, 43629.87),
    ("compraventa", 483132.01, 483132.01, {}, 10664.77, 1559.4, 0, 47704.6),
    ("compraventa", 966263.01, 966263.01, {}, 30335.28, 5457.9, 0, 82029.24),
    ("compraventa", 1449394, 1449394, {}, 48651.74, 18230.8, 0, 118574.41),
    ("compraventa", 1449394.01, 1449394.01, {}, 55601.99, 20835.2, 7168.89, 135297.95),
    ("compraventa", 1770639, 1770639, {}, 70654.26, 20835.2, 8286.82, 155095.84),
    ("compraventa", 1770639.01, 1770639.01, {}, 79486.05, 23439.6, 8286.82, 166532.03),
    ("compraventa", 2508403, 2508403, {}, 118774.19, 23439.6, 10854.24, 222217.33),
    ("compraventa", 2508403.01, 2508403.01, {}, 131971.32, 26044, 10854.24, 238018.86),
    ("compraventa", 1e6, 3e6, {"jor": False}, 161180.72, 26044, 12565, 273481.08),
    ("adjudicacion", 2508403, 2508403, {}, 26394.26, 5208.8, 0, 100752.36),
    ("adjudicacion", 2508403.01, 2508403.01, {}, 79182.79, 15626.4, 0, 163958.49),
    ("adjudicacion", 2951062, 2951062, {}, 94898.07, 15626.4, 0, 183763.67),
    ("adjudicacion", 2951062.01, 2951062.01, {}, 158163.46, 26044, 12394.7, 269841.36),
    ("adjudicacion", 2e6, 3e6, {"ban": True, "cred": 1500000}, 20377.82, 10417.6, 0, 108027.12),
]


@pytest.fixture(scope="module")
def motor(navegador):
    """Una sola página para todos los casos (el motor no guarda estado entre cálculos)."""
    from conftest import HTML
    page = navegador.new_page()
    page.goto(HTML.as_uri())

    def calc(perfil, cad, op, ver, **extra):
        c = {"perfil": perfil, "op": op, "cad": cad, "jor": True, "ban": False, "cred": 0,
             "av_b": False, "gdc": False, "ver": ver, **extra}
        return page.evaluate("c => calcular(c)", c)
    yield calc
    page.close()


def revisar(r, isai, der, aval, total):
    if isai is not None:
        assert r["isai"] == isai
    if der is not None:
        assert r["derechos"] == der
    assert r["avaluo"] == aval
    assert r["total"] == total


@pytest.mark.parametrize("perfil, cad, op, opc, isai, der, aval, total", CASOS_2026)
def test_tablas_2026(motor, perfil, cad, op, opc, isai, der, aval, total):
    revisar(motor(perfil, cad, op, "2026", **opc), isai, der, aval, total)


@pytest.mark.parametrize("perfil, cad, op, opc, isai, der, aval, total", CASOS_2027)
def test_tablas_2027(motor, perfil, cad, op, opc, isai, der, aval, total):
    revisar(motor(perfil, cad, op, "2027-01", **opc), isai, der, aval, total)


def test_porcentaje_adquirido_reduce_isai(motor):
    completo = motor("compraventa", 3e6, 3e6, "2027-01")
    mitad = motor("compraventa", 3e6, 3e6, "2027-01", pct_adq=50)
    assert 0 < mitad["isai"] < completo["isai"]


@pytest.mark.parametrize("fecha, version", [("2026-06-15", "2026"), ("2026-12-31", "2026"),
                                             ("2027-01-01", "2027-01")])
def test_version_por_fecha(pagina, fecha, version):
    """La página elige sola las tablas según la fecha de hoy."""
    page = pagina.abrir()
    assert page.evaluate("f => versionPorFecha(f)", fecha) == version
