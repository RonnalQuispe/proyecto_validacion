"""Validaciones de dominio del producto (RF-06 de la ERS, IEEE 830-1998)."""
import math
import re

_PATRON_ENTERO = re.compile(r"-?\d+")


def texto_valido(valor):
    """True si es una cadena con al menos un carácter distinto de espacio."""
    return isinstance(valor, str) and valor.strip() != ""


def convertir_decimal(valor):
    """Devuelve un float finito o None si el valor no es un decimal válido."""
    if isinstance(valor, bool):
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    return numero if math.isfinite(numero) else None


def convertir_entero(valor):
    """Devuelve un int o None si el valor no es un entero válido."""
    if isinstance(valor, bool):
        return None
    if isinstance(valor, int):
        return valor
    if isinstance(valor, str) and _PATRON_ENTERO.fullmatch(valor.strip()):
        return int(valor.strip())
    return None


def validar_producto(nombre, categoria, precio, cantidad):
    errores = {}
    if not texto_valido(nombre):
        errores["nombre"] = "El nombre es obligatorio y no puede contener solo espacios."
    if not texto_valido(categoria):
        errores["categoria"] = "La categoría es obligatoria y no puede contener solo espacios."
    p = convertir_decimal(precio)
    if p is None:
        errores["precio"] = "El precio debe ser un número decimal válido."
    elif p < 0:
        errores["precio"] = "El precio no puede ser negativo."
    c = convertir_entero(cantidad)
    if c is None:
        errores["cantidad"] = "La cantidad debe ser un número entero."
    elif c < 0:
        errores["cantidad"] = "La cantidad no puede ser negativa."
    return errores
