# Sistema Web de Gestión de Inventario (Grupo 6)

Implementación de referencia derivada de la ERS (IEEE 830-1998) para la actividad de V&V.

## Instalación y ejecución
```bash
pip install flask pytest pytest-cov playwright requests
playwright install chromium
python app.py                      # http://127.0.0.1:5000
python alerta_stock_demo.py        # demostración por consola de los límites
```
## Pruebas
```bash
python -m pytest tests/test_caja_blanca.py -v --cov=validaciones --cov-branch   # caja blanca
python ejecutar_caja_negra.py                                                   # caja negra (UI)
```
Variables: `INVENTARIO_DB` (ruta de la base SQLite), `PORT`.
Umbral de bajo stock: `UMBRAL_BAJO_STOCK = 5` en `app.py` (supuesto de DP-01).
El inventario incluye el mensaje calculado `alertaStock` en sus respuestas API y en la tabla existente.
La lógica y sus pruebas están en `alerta_stock.py` y `tests/test_alerta_stock.py`.
