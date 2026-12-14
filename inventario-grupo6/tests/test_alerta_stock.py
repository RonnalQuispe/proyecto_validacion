"""Pruebas del algoritmo de alertas de stock y su integración con la API."""
import pytest

from app import app
from alerta_stock import (Nivel, UMBRAL_POR_DEFECTO, evaluar,
                          generar_alertas, notificar)


def test_evaluar_agotado():
    """Clasifica el stock cero como agotado."""
    assert evaluar(0, 5) == Nivel.AGOTADO


@pytest.mark.parametrize("stock", [1, 5])
def test_evaluar_bajo_stock_positivo_hasta_umbral(stock):
    """Clasifica como bajo el stock positivo que alcanza el umbral."""
    assert evaluar(stock, 5) == Nivel.BAJO


def test_evaluar_normal_justo_sobre_umbral():
    """Clasifica como normal el primer valor sobre el umbral."""
    assert evaluar(6, 5) == Nivel.NORMAL


def test_evaluar_usa_umbral_por_defecto():
    """Usa cinco unidades cuando no se especifica el umbral."""
    assert evaluar(5) == Nivel.BAJO
    assert UMBRAL_POR_DEFECTO == 5


def test_evaluar_rechaza_stock_negativo():
    """Rechaza existencias negativas."""
    with pytest.raises(ValueError, match="stock no puede ser negativo"):
        evaluar(-1, 5)


def test_evaluar_rechaza_umbral_negativo():
    """Rechaza umbrales negativos."""
    with pytest.raises(ValueError, match="umbral no puede ser negativo"):
        evaluar(5, -1)


@pytest.mark.parametrize("nombre", [None, "", "   "])
def test_notificar_rechaza_nombre_nulo_o_vacio(nombre):
    """Rechaza nombres nulos, vacíos o formados solo por espacios."""
    with pytest.raises(ValueError, match="nombre del producto es obligatorio"):
        notificar(nombre, 1, 5)


def test_notificar_devuelve_mensaje_segun_nivel():
    """Genera un mensaje distinto para cada nivel de existencias."""
    assert notificar("Cuaderno", 0, 5) == "ALERTA: 'Cuaderno' está agotado."
    assert notificar("Cuaderno", 1, 5) == (
        "AVISO: 'Cuaderno' tiene bajo stock (1 unidades).")
    assert notificar("Cuaderno", 6, 5) == (
        "OK: 'Cuaderno' tiene stock suficiente (6 unidades).")


def test_generar_alertas_ignora_productos_nulos():
    """Omite productos nulos y alerta por los productos agotados."""
    productos = [None, {"nombre": "Lápiz", "cantidad": 0}, None]
    assert generar_alertas(productos, 5) == [
        "ALERTA: 'Lápiz' está agotado."
    ]


def test_generar_alertas_lista_vacia():
    """Devuelve una lista vacía si no hay productos."""
    assert not generar_alertas([], 5)
    assert not generar_alertas(None, 5)


def test_generar_alertas_rechaza_umbral_negativo_aunque_no_haya_productos():
    """Valida el umbral incluso si la lista no contiene productos."""
    with pytest.raises(ValueError, match="umbral no puede ser negativo"):
        generar_alertas([], -1)


def test_generar_alertas_lista_mixta_solo_incluye_alertas():
    """Devuelve mensajes solo para productos bajos o agotados."""
    productos = [
        {"nombre": "Lápiz", "cantidad": 0},
        {"nombre": "Cuaderno", "cantidad": 1},
        {"nombre": "Regla", "cantidad": 5},
        {"nombre": "Carpeta", "cantidad": 6},
    ]
    assert generar_alertas(productos, 5) == [
        "ALERTA: 'Lápiz' está agotado.",
        "AVISO: 'Cuaderno' tiene bajo stock (1 unidades).",
        "AVISO: 'Regla' tiene bajo stock (5 unidades).",
    ]


def test_api_expone_alerta_calculada_en_listado_y_bajo_stock(
        tmp_path, monkeypatch):
    """Incluye el mensaje calculado en las respuestas de productos."""
    monkeypatch.setenv("INVENTARIO_DB", str(tmp_path / "inventario.db"))
    cliente = app.test_client()
    respuesta = cliente.post("/api/productos", json={
        "nombre": "Cuaderno", "categoria": "Papelería",
        "precio": "2.50", "cantidad": "1",
    })
    assert respuesta.status_code == 201
    assert respuesta.get_json()["producto"]["alertaStock"] == (
        "AVISO: 'Cuaderno' tiene bajo stock (1 unidades).")

    for ruta in ("/api/productos", "/api/productos/bajo-stock"):
        listado = cliente.get(ruta).get_json()["productos"]
        assert listado[0]["alertaStock"] == (
            "AVISO: 'Cuaderno' tiene bajo stock (1 unidades).")
