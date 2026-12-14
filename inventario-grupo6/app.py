"""Sistema Web de Gestión de Inventario para una Tienda (Grupo 6, ERS IEEE 830-1998)."""
import os
import sqlite3

from flask import Flask, jsonify, request, send_from_directory

from alerta_stock import UMBRAL_POR_DEFECTO, notificar
from validaciones import (convertir_decimal, convertir_entero,
                          validar_producto)

UMBRAL_BAJO_STOCK = UMBRAL_POR_DEFECTO  # DP-01: supuesto sujeto a aprobación
MSG_ERROR_BD = "No se pudo acceder al inventario. Intente nuevamente."
MSG_NO_EXISTE = "El producto ya no existe en el inventario."

app = Flask(__name__, static_folder="static", static_url_path="/static")


def obtener_conexion():
    """Abre la base de datos y garantiza la existencia de la tabla."""
    ruta = os.environ.get("INVENTARIO_DB", "inventario.db")
    conn = sqlite3.connect(ruta)
    conn.row_factory = sqlite3.Row
    conn.execute(
        "CREATE TABLE IF NOT EXISTS producto ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT NOT NULL, "
        "categoria TEXT NOT NULL, precio REAL NOT NULL CHECK (precio >= 0), "
        "cantidad INTEGER NOT NULL CHECK (cantidad >= 0))")
    return conn


def fila_a_dict(fila):
    """Convierte una fila SQLite y añade su mensaje de stock."""
    producto = {k: fila[k] for k in fila.keys()}
    producto["alertaStock"] = notificar(
        producto["nombre"], producto["cantidad"], UMBRAL_BAJO_STOCK)
    return producto


def extraer_datos():
    """Obtiene los campos del producto desde la solicitud JSON."""
    datos = request.get_json(silent=True) or {}
    return (datos.get("nombre"), datos.get("categoria"),
            datos.get("precio"), datos.get("cantidad"))


def normalizar(nombre, categoria, precio, cantidad):
    """Normaliza los valores ya validados antes de persistirlos."""
    return (nombre.strip(), categoria.strip(),
            round(convertir_decimal(precio), 2), convertir_entero(cantidad))


@app.errorhandler(sqlite3.Error)
def error_bd(_exc):
    """Devuelve un error explícito cuando falla una operación SQLite."""
    return jsonify({"error": MSG_ERROR_BD}), 500


@app.get("/")
def inicio():
    """Sirve la página principal de la aplicación."""
    return send_from_directory("static", "index.html")


@app.get("/api/productos")
def listar():
    """Devuelve todos los productos y el umbral de stock."""
    conn = obtener_conexion()
    try:
        filas = conn.execute("SELECT * FROM producto ORDER BY id").fetchall()
    finally:
        conn.close()
    return jsonify({"productos": [fila_a_dict(f) for f in filas],
                    "umbral": UMBRAL_BAJO_STOCK})


@app.get("/api/productos/bajo-stock")
def bajo_stock():
    """Devuelve los productos cuyo stock alcanza el umbral."""
    conn = obtener_conexion()
    try:
        filas = conn.execute(
            "SELECT * FROM producto WHERE cantidad <= ? ORDER BY cantidad, id",
            (UMBRAL_BAJO_STOCK,)).fetchall()
    finally:
        conn.close()
    return jsonify({"productos": [fila_a_dict(f) for f in filas],
                    "umbral": UMBRAL_BAJO_STOCK})


@app.post("/api/productos")
def registrar():
    """Valida y registra un producto nuevo."""
    campos = extraer_datos()
    errores = validar_producto(*campos)
    if errores:
        return jsonify({"errores": errores}), 400
    valores = normalizar(*campos)
    conn = obtener_conexion()
    try:
        with conn:  # transacción atómica (RNF-04)
            cur = conn.execute(
                "INSERT INTO producto (nombre, categoria, precio, cantidad) "
                "VALUES (?, ?, ?, ?)", valores)
            nuevo = conn.execute("SELECT * FROM producto WHERE id = ?",
                                 (cur.lastrowid,)).fetchone()
    finally:
        conn.close()
    return jsonify({"mensaje": "Producto registrado correctamente.",
                    "producto": fila_a_dict(nuevo)}), 201


@app.put("/api/productos/<int:pid>")
def actualizar(pid):
    """Valida y actualiza un producto existente."""
    campos = extraer_datos()
    errores = validar_producto(*campos)
    if errores:
        return jsonify({"errores": errores}), 400
    valores = normalizar(*campos)
    conn = obtener_conexion()
    try:
        with conn:
            cur = conn.execute(
                "UPDATE producto SET nombre=?, categoria=?, precio=?, "
                "cantidad=? WHERE id=?", valores + (pid,))
            if cur.rowcount == 0:
                return jsonify({"error": MSG_NO_EXISTE}), 404
            fila = conn.execute("SELECT * FROM producto WHERE id = ?",
                                (pid,)).fetchone()
    finally:
        conn.close()
    return jsonify({"mensaje": "Producto actualizado correctamente.",
                    "producto": fila_a_dict(fila)})


@app.delete("/api/productos/<int:pid>")
def eliminar(pid):
    """Elimina un producto existente del inventario."""
    conn = obtener_conexion()
    try:
        with conn:
            cur = conn.execute("DELETE FROM producto WHERE id = ?", (pid,))
            if cur.rowcount == 0:
                return jsonify({"error": MSG_NO_EXISTE}), 404
    finally:
        conn.close()
    return jsonify({"mensaje": "Producto eliminado correctamente."})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)))
