"""Lógica de alertas de stock.

Pseudocódigo:
    evaluar(stock, umbral):
        SI umbral es negativo: lanzar ValueError
        SI stock es negativo: lanzar ValueError
        SI stock es cero: devolver AGOTADO
        SI stock es menor o igual al umbral: devolver BAJO
        EN OTRO CASO: devolver NORMAL
    generar_alertas(productos, umbral):
        crear una lista vacía
        PARA cada producto:
            SI el producto es nulo: continuar
            evaluar su cantidad
            SI su nivel es BAJO o AGOTADO: agregar su mensaje
        devolver la lista
"""
from enum import Enum

UMBRAL_POR_DEFECTO = 5


class Nivel(Enum):
    """Niveles posibles de existencias para un producto."""

    AGOTADO = "AGOTADO"
    BAJO = "BAJO"
    NORMAL = "NORMAL"


def _validar_umbral(umbral):
    """Lanza ValueError si el umbral no es válido."""
    # La regla rechaza umbrales negativos antes de evaluar el stock.
    if umbral < 0:
        raise ValueError("El umbral no puede ser negativo.")


def evaluar(stock, umbral=UMBRAL_POR_DEFECTO):
    """Devuelve el nivel de stock según el umbral indicado."""
    _validar_umbral(umbral)
    # La regla rechaza existencias negativas.
    if stock < 0:
        raise ValueError("El stock no puede ser negativo.")
    # Sin unidades, el producto está agotado.
    if stock == 0:
        return Nivel.AGOTADO
    # Un stock positivo que alcanza el umbral se considera bajo.
    if stock <= umbral:
        return Nivel.BAJO
    # Cualquier cantidad superior al umbral es normal.
    return Nivel.NORMAL


def notificar(nombre, stock, umbral=UMBRAL_POR_DEFECTO):
    """Construye el mensaje correspondiente al producto y su nivel."""
    # El nombre es obligatorio para construir un mensaje identificable.
    if not isinstance(nombre, str) or not nombre.strip():
        raise ValueError("El nombre del producto es obligatorio.")

    nivel = evaluar(stock, umbral)
    nombre = nombre.strip()
    # Se genera un mensaje distinto para cada nivel de stock.
    if nivel == Nivel.AGOTADO:
        return f"ALERTA: '{nombre}' está agotado."
    if nivel == Nivel.BAJO:
        return f"AVISO: '{nombre}' tiene bajo stock ({stock} unidades)."
    return f"OK: '{nombre}' tiene stock suficiente ({stock} unidades)."


def generar_alertas(productos, umbral=UMBRAL_POR_DEFECTO):
    """Devuelve mensajes solo para productos bajos o agotados."""
    alertas = []
    _validar_umbral(umbral)
    # Una colección nula equivale a no tener productos que revisar.
    if productos is None:
        return alertas
    # Se recorren todos los productos y se omiten las entradas nulas.
    for producto in productos:
        if producto is None:
            continue
        stock = producto["cantidad"]
        nivel = evaluar(stock, umbral)
        # Solo se devuelven mensajes que requieren atención.
        if nivel in (Nivel.BAJO, Nivel.AGOTADO):
            alertas.append(notificar(producto["nombre"], stock, umbral))
    return alertas
