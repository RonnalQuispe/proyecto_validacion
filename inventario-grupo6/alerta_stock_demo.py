"""Demostración por consola de los límites de las alertas de stock."""
from alerta_stock import UMBRAL_POR_DEFECTO, notificar


def main():
    """Imprime resultados de alerta para valores normales y límites."""
    casos = [
        ("Cuaderno", 0, UMBRAL_POR_DEFECTO),
        ("Cuaderno", 1, UMBRAL_POR_DEFECTO),
        ("Cuaderno", 5, UMBRAL_POR_DEFECTO),
        ("Cuaderno", 6, UMBRAL_POR_DEFECTO),
        ("Cuaderno", -1, UMBRAL_POR_DEFECTO),
        ("Cuaderno", 5, -1),
    ]
    for nombre, stock, umbral in casos:
        try:
            print(notificar(nombre, stock, umbral))
        except ValueError as error:
            print(f"Error controlado: {error}")


if __name__ == "__main__":
    main()
