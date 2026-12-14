"""Pruebas de caja blanca: cobertura de decisión de validar_producto (RF-06)."""
import pytest
from validaciones import validar_producto

OK = dict(nombre="Cuaderno", categoria="Papelería", precio="2.50", cantidad="10")


def caso(**cambios):
    datos = dict(OK); datos.update(cambios)
    return validar_producto(**datos)


# --- 7 casos independientes = V(G) ---------------------------------------
def test_CB01_todo_valido_D1F_D2F_D3F_D4F_D5F_D6F():
    assert caso() == {}

def test_CB02_nombre_solo_espacios_D1V():
    assert set(caso(nombre="   ")) == {"nombre"}

def test_CB03_categoria_vacia_D2V():
    assert set(caso(categoria="")) == {"categoria"}

def test_CB04_precio_no_numerico_D3V():
    e = caso(precio="abc")
    assert set(e) == {"precio"} and "decimal" in e["precio"]

def test_CB05_precio_negativo_D3F_D4V():
    e = caso(precio="-1")
    assert set(e) == {"precio"} and "negativo" in e["precio"]

def test_CB06_cantidad_no_entera_D5V():
    e = caso(cantidad="2.5")
    assert set(e) == {"cantidad"} and "entero" in e["cantidad"]

def test_CB07_cantidad_negativa_D5F_D6V():
    e = caso(cantidad="-3")
    assert set(e) == {"cantidad"} and "negativa" in e["cantidad"]

# --- Casos complementarios (valores límite y funciones auxiliares) -------
def test_CB08_limites_cero_son_validos():
    assert caso(precio="0", cantidad="0") == {}

def test_CB09_todos_invalidos_acumula_cuatro_errores():
    assert set(validar_producto(None, "", "x", "y")) == {"nombre", "categoria", "precio", "cantidad"}

@pytest.mark.parametrize("precio", [float("nan"), float("inf"), True, None, ""])
def test_CB10_precio_no_finito_o_tipo_invalido(precio):
    assert "precio" in caso(precio=precio)

@pytest.mark.parametrize("cantidad", [True, None, 3.5, "", "1e3"])
def test_CB11_cantidad_tipo_invalido(cantidad):
    assert "cantidad" in caso(cantidad=cantidad)

def test_CB12_cantidad_entera_numerica_valida():
    assert caso(cantidad=7, precio=1) == {}

def test_CB13_nombre_no_texto():
    assert "nombre" in caso(nombre=123)
