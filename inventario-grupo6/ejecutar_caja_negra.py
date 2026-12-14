"""Ejecución de los casos de uso sobre el sistema real (UI en Chromium vía Playwright)."""
import json, os, sqlite3, subprocess, sys, time, requests
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5055"
BASE_ERR = "http://127.0.0.1:5056"
DB = "/tmp/inv_prueba.db"
EV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evidencias")


class Reg:
    def __init__(self): self.obs, self.ok = [], []
    def paso(self, cond, texto):
        self.ok.append(bool(cond)); self.obs.append(texto)


def reset():
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS producto (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT NOT NULL, categoria TEXT NOT NULL, precio REAL NOT NULL CHECK (precio >= 0), cantidad INTEGER NOT NULL CHECK (cantidad >= 0))")
    c.execute("DELETE FROM producto"); c.execute("DELETE FROM sqlite_sequence"); c.commit(); c.close()


def sembrar(*prods):
    ids = []
    for n, c, p, q in prods:
        r = requests.post(BASE + "/api/productos", json=dict(nombre=n, categoria=c, precio=p, cantidad=q))
        ids.append(r.json()["producto"]["id"])
    return ids


def filas(pg):
    return pg.eval_on_selector_all("#tabla-productos tbody tr",
        "els=>els.map(e=>[...e.children].slice(0,4).map(td=>td.textContent))")


def msg(pg): return pg.inner_text("#mensaje").strip()


def err(pg, c): return pg.inner_text("#err-" + c).strip()


def llenar(pg, n="", c="", p="", q=""):
    for k, v in zip(["nombre", "categoria", "precio", "cantidad"], [n, c, p, q]):
        pg.fill("#" + k, v)


def abrir(pg, url=BASE):
    pg.goto(url); pg.wait_for_load_state("networkidle")


def foto(pg, nombre): pg.screenshot(path=os.path.join(EV, nombre + ".png"), full_page=True)


def clic_guardar(pg):
    pg.click("#btn-guardar"); pg.wait_for_selector("#mensaje:not(:empty)", timeout=3000)


# ----------------------------- CU-01 ---------------------------------------
def cu1_001(pg):
    r = Reg(); reset(); abrir(pg)
    etiquetas = [pg.inner_text(f"label[for={k}]") for k in ["nombre", "categoria", "precio", "cantidad"]]
    r.paso(etiquetas == ["Nombre", "Categoría", "Precio (USD)", "Cantidad"], "Etiquetas visibles: " + ", ".join(etiquetas) + ".")
    ys = [pg.locator("#" + k).bounding_box() for k in ["nombre", "categoria", "precio", "cantidad"]]
    alin = max(b["y"] for b in ys) - min(b["y"] for b in ys)
    r.paso(alin <= 1, f"Los cuatro campos comparten la misma línea base (desviación vertical {alin:.0f} px).")
    r.paso(pg.is_visible("#btn-guardar") and pg.inner_text("#btn-guardar") == "Guardar", "Botón \"Guardar\" visible. Título del formulario: \"" + pg.inner_text("#titulo-form") + "\".")
    foto(pg, "CU1_A001_campos_en_pantalla"); return r


def cu1_002(pg):
    r = Reg(); reset(); abrir(pg)
    llenar(pg, "Cuaderno", "Papelería", "2.50", "10")
    t0 = time.perf_counter(); clic_guardar(pg); ms = (time.perf_counter() - t0) * 1000
    r.paso(msg(pg) == "Producto registrado correctamente.", f"Mensaje de confirmación: \"{msg(pg)}\" (aparece en ~{ms:.0f} ms).")
    f = filas(pg)
    r.paso(f == [["Cuaderno", "Papelería", "$2.50", "10"]], f"Tabla con {len(f)} fila: {f[0] if f else '-'}.")
    r.paso(pg.input_value("#nombre") == "" and pg.input_value("#precio") == "", "Formulario limpio tras guardar.")
    r.extra = dict(ms=round(ms))
    foto(pg, "CU1_A002_registro_valido"); return r


def _rechazo(pg, datos, campos, nombre_foto, textos):
    r = Reg(); reset(); sembrar(("Lápiz", "Papelería", 0.5, 20)); abrir(pg)
    llenar(pg, *datos); clic_guardar(pg)
    for c in campos:
        marcado = "invalido" in (pg.get_attribute("#" + c, "class") or "")
        r.paso(err(pg, c) != "" and marcado, f"Campo \"{c}\" resaltado en rojo con el mensaje: \"{err(pg, c)}\".")
    f = filas(pg)
    r.paso(len(f) == 1, f"El inventario conserva {len(f)} registro (sin alteraciones). Mensaje general: \"{msg(pg)}\".")
    foto(pg, nombre_foto); return r


def cu1_003(pg): return _rechazo(pg, ("", "Papelería", "2.50", "10"), ["nombre"], "CU1_A003_nombre_vacio", None)
def cu1_004(pg): return _rechazo(pg, ("     ", "Papelería", "2.50", "10"), ["nombre"], "CU1_A004_nombre_espacios", None)
def cu1_005(pg): return _rechazo(pg, ("Regla", "Papelería", "-1", "-3"), ["precio", "cantidad"], "CU1_A005_valores_negativos", None)
def cu1_006(pg): return _rechazo(pg, ("Regla", "Papelería", "abc", "2.5"), ["precio", "cantidad"], "CU1_A006_valores_no_numericos", None)


# ----------------------------- CU-02 ---------------------------------------
def cu2_001(pg):
    r = Reg(); reset(); sembrar(("Cuaderno", "Papelería", 2.5, 10), ("Jabón", "Aseo", 1.2, 30)); abrir(pg)
    f = filas(pg)
    r.paso(pg.inner_text("#titulo-vista") == "Inventario", "Se muestra la vista \"Inventario\".")
    r.paso(f == [["Cuaderno", "Papelería", "$2.50", "10"], ["Jabón", "Aseo", "$1.20", "30"]], f"La tabla lista {len(f)} productos íntegros: {f}.")
    foto(pg, "CU2_C001_listado"); return r


def cu2_002(pg):
    r = Reg(); reset(); abrir(pg)
    r.paso(pg.inner_text("#estado-vacio") == "Inventario vacío." and pg.is_visible("#estado-vacio"), f"Mensaje de estado vacío: \"{pg.inner_text('#estado-vacio')}\".")
    r.paso(not pg.is_visible("#tabla-productos"), "La tabla de productos no se muestra.")
    foto(pg, "CU2_C002_inventario_vacio"); return r


def cu2_003(pg):
    r = Reg(); abrir(pg, BASE_ERR)
    r.paso(pg.inner_text("#mensaje").strip() != "" and "error" in pg.get_attribute("#mensaje", "class"), f"Mensaje de error explícito: \"{msg(pg)}\".")
    r.paso(not pg.is_visible("#estado-vacio"), "El fallo no se enmascara como \"Inventario vacío\".")
    r.paso("sqlite" not in msg(pg).lower() and "traceback" not in msg(pg).lower(), "El mensaje no expone detalles internos del motor de base de datos.")
    foto(pg, "CU2_C003_error_lectura"); return r


# ----------------------------- CU-03 ---------------------------------------
def _dos(pg):
    reset(); ids = sembrar(("Cuaderno", "Papelería", 2.5, 10), ("Jabón", "Aseo", 1.2, 30)); abrir(pg); return ids


def cu3_001(pg):
    r = Reg(); _dos(pg)
    pg.locator("tr").nth(1).locator(".btn-editar").click()
    r.paso(pg.input_value("#nombre") == "Cuaderno" and pg.input_value("#precio") == "2.5" and pg.inner_text("#titulo-form") == "Editar producto",
           f"Formulario en modo \"{pg.inner_text('#titulo-form')}\" con datos actuales: {pg.input_value('#nombre')}, {pg.input_value('#categoria')}, {pg.input_value('#precio')}, {pg.input_value('#cantidad')}.")
    foto(pg, "CU3_U001a_formulario_edicion")
    pg.fill("#precio", "3.00"); clic_guardar(pg)
    f = filas(pg)
    r.paso(msg(pg) == "Producto actualizado correctamente.", f"Mensaje: \"{msg(pg)}\".")
    r.paso(f[0] == ["Cuaderno", "Papelería", "$3.00", "10"], f"Fila editada: {f[0]} (nombre, categoría y stock intactos).")
    r.paso(f[1] == ["Jabón", "Aseo", "$1.20", "30"], f"Otro producto sin cambios: {f[1]}.")
    foto(pg, "CU3_U001b_precio_actualizado"); return r


def cu3_002(pg):
    r = Reg(); _dos(pg)
    pg.locator("tr").nth(1).locator(".btn-editar").click(); pg.fill("#precio", "abc"); clic_guardar(pg)
    marc = "invalido" in (pg.get_attribute("#precio", "class") or "")
    r.paso(err(pg, "precio") != "" and marc, f"Rechazo inmediato con mensaje en el campo precio: \"{err(pg, 'precio')}\".")
    pg.click("#btn-cancelar")
    f = filas(pg)
    r.paso(f[0] == ["Cuaderno", "Papelería", "$2.50", "10"], f"Tras cancelar, el producto conserva sus valores previos: {f[0]}.")
    foto(pg, "CU3_U002_edicion_invalida"); return r


def cu3_003(pg):
    r = Reg(); ids = _dos(pg)
    pg.locator("tr").nth(1).locator(".btn-editar").click()
    requests.delete(f"{BASE}/api/productos/{ids[0]}")  # eliminación concurrente
    pg.fill("#precio", "3.00"); clic_guardar(pg)
    r.paso("ya no existe" in msg(pg), f"Mensaje: \"{msg(pg)}\".")
    f = filas(pg)
    r.paso(f == [["Jabón", "Aseo", "$1.20", "30"]], f"El listado se refresca y no reaparece el producto eliminado: {f}.")
    foto(pg, "CU3_U003_producto_inexistente"); return r


# ----------------------------- CU-04 ---------------------------------------
def cu4_001(pg):
    r = Reg(); _dos(pg)
    pg.locator("tr").nth(1).locator(".btn-eliminar").click()
    r.paso(pg.is_visible("#dlg-eliminar"), f"Diálogo modal visible: \"{pg.inner_text('#dlg-texto')}\".")
    foto(pg, "CU4_E001a_confirmacion")
    pg.click("#btn-confirmar-eliminar"); pg.wait_for_selector("#mensaje.ok")
    f = filas(pg)
    r.paso(msg(pg) == "Producto eliminado correctamente.", f"Mensaje: \"{msg(pg)}\".")
    r.paso(f == [["Jabón", "Aseo", "$1.20", "30"]], f"El producto eliminado ya no figura; el otro permanece: {f}.")
    foto(pg, "CU4_E001b_eliminado"); return r


def cu4_002(pg):
    r = Reg(); _dos(pg)
    pg.locator("tr").nth(1).locator(".btn-eliminar").click(); pg.click("#btn-cancelar-eliminar")
    r.paso(not pg.is_visible("#dlg-eliminar"), "El diálogo se cierra al cancelar.")
    r.paso(len(filas(pg)) == 2, f"El inventario conserva {len(filas(pg))} productos.")
    return r


def cu4_003(pg):
    r = Reg(); ids = _dos(pg)
    pg.locator("tr").nth(1).locator(".btn-eliminar").click()
    requests.delete(f"{BASE}/api/productos/{ids[0]}")
    pg.click("#btn-confirmar-eliminar"); pg.wait_for_selector("#mensaje.error")
    r.paso("ya no existe" in msg(pg), f"Mensaje: \"{msg(pg)}\".")
    r.paso(len(filas(pg)) == 1, "El listado se actualiza sin errores de página.")
    foto(pg, "CU4_E003_ya_eliminado"); return r


# ----------------------------- CU-05 ---------------------------------------
def cu5_001(pg):
    r = Reg(); reset(); sembrar(("Producto A", "Prueba", 1, 4), ("Producto B", "Prueba", 1, 5), ("Producto C", "Prueba", 1, 6)); abrir(pg)
    pg.click("#btn-bajo-stock"); pg.wait_for_function("document.querySelectorAll('#tabla-productos tbody tr').length>0")
    f = filas(pg); nombres = [x[0] for x in f]
    r.paso(pg.inner_text("#titulo-vista") == "Productos con bajo stock", "Se muestra la vista \"Productos con bajo stock\".")
    r.paso(nombres == ["Producto A", "Producto B"], f"Con umbral 5 y stocks 4, 5 y 6 se listan exactamente: {[(x[0], x[3]) for x in f]}.")
    r.paso("Producto C" not in nombres, "El producto con stock 6 (sobre el umbral) no aparece.")
    foto(pg, "CU5_B001_bajo_stock"); return r


def cu5_002(pg):
    r = Reg(); reset(); sembrar(("Producto C", "Prueba", 1, 6)); abrir(pg)
    pg.click("#btn-bajo-stock"); pg.wait_for_selector("#mensaje.warn")
    r.paso(msg(pg) == "No hay alertas de bajo stock.", f"Mensaje: \"{msg(pg)}\".")
    r.paso(pg.inner_text("#estado-vacio") == "No hay productos con bajo stock.", f"Estado de la vista: \"{pg.inner_text('#estado-vacio')}\".")
    foto(pg, "CU5_B002_sin_alertas"); return r


def cu5_003(pg):
    r = Reg(); reset(); sembrar(("Producto A", "Prueba", 1, 4), ("Producto B", "Prueba", 1, 5)); abrir(pg)
    pg.click("#btn-bajo-stock"); pg.wait_for_function("document.querySelectorAll('#tabla-productos tbody tr').length==2")
    pg.locator("tr").nth(1).locator(".btn-eliminar").click(); pg.click("#btn-confirmar-eliminar"); pg.wait_for_selector("#mensaje.ok")
    f = filas(pg)
    r.paso([x[0] for x in f] == ["Producto B"], f"Tras eliminar \"Producto A\" (CU-04) la alerta lista solo: {[x[0] for x in f]}.")
    return r


CASOS = [
 ("CU1", "A-001", "Verificación de campos en pantalla", "Verificar que los campos del formulario de registro estén en pantalla, con etiquetas legibles y alineados entre sí.", "Acceso al sistema habilitado. Navegador moderno.", ["1) Abrir la pantalla principal del sistema.", "2) Verificar las etiquetas Nombre, Categoría, Precio y Cantidad.", "3) Verificar la alineación entre campos y el botón \"Guardar\"."], ["1) Se muestran los 4 campos con etiquetas legibles.", "2) Los campos están alineados en una misma línea.", "3) El botón \"Guardar\" es visible."], "RF-01, RNF-01", cu1_001),
 ("CU1", "A-002", "Registro de producto válido", "Registrar un producto con datos válidos (CA-01a).", "Formulario de registro abierto; inventario vacío.", ["1) Ingresar Nombre: Cuaderno, Categoría: Papelería, Precio: 2.50, Cantidad: 10.", "2) Presionar \"Guardar\".", "3) Revisar el listado."], ["1) El sistema muestra mensaje de confirmación en menos de 500 ms (RNF-01).", "2) El listado muestra 1 producto más con los datos exactos.", "3) El formulario queda limpio."], "RF-01, CA-01a, RNF-01", cu1_002),
 ("CU1", "A-003", "Registro con nombre vacío", "Rechazar el alta cuando el nombre está en blanco (CA-01b).", "Formulario abierto; 1 producto existente.", ["1) Dejar Nombre vacío; Categoría: Papelería, Precio: 2.50, Cantidad: 10.", "2) Presionar \"Guardar\"."], ["1) El campo Nombre se resalta con mensaje descriptivo.", "2) El inventario no se modifica."], "RF-01, RF-06, CA-01b, CA-06b", cu1_003),
 ("CU1", "A-004", "Registro con nombre compuesto solo de espacios", "Rechazar nombres formados únicamente por espacios (RF-06).", "Formulario abierto; 1 producto existente.", ["1) Ingresar 5 espacios en Nombre; Categoría: Papelería, Precio: 2.50, Cantidad: 10.", "2) Presionar \"Guardar\"."], ["1) El campo Nombre se resalta con mensaje descriptivo.", "2) El inventario no se modifica."], "RF-06, CA-06b", cu1_004),
 ("CU1", "A-005", "Registro con precio y cantidad negativos", "Rechazar números negativos (RF-06, valores límite).", "Formulario abierto; 1 producto existente.", ["1) Ingresar Nombre: Regla, Categoría: Papelería, Precio: -1, Cantidad: -3.", "2) Presionar \"Guardar\"."], ["1) Se resaltan Precio y Cantidad con mensajes contextuales.", "2) El inventario no se modifica."], "RF-06, CA-06b", cu1_005),
 ("CU1", "A-006", "Registro con valores no numéricos", "Rechazar texto en precio y decimales en cantidad (RF-06).", "Formulario abierto; 1 producto existente.", ["1) Ingresar Nombre: Regla, Categoría: Papelería, Precio: abc, Cantidad: 2.5.", "2) Presionar \"Guardar\"."], ["1) Se resaltan Precio y Cantidad con mensajes contextuales.", "2) El inventario no se modifica."], "RF-06, CA-06b", cu1_006),
 ("CU2", "C-001", "Consulta con productos existentes", "Visualizar el listado con datos íntegros (CA-02a).", "2 productos registrados.", ["1) Abrir la pantalla principal / presionar \"Ver inventario\".", "2) Revisar la tabla."], ["1) Se muestra la vista Inventario.", "2) Cada producto muestra nombre, categoría, precio y stock exactos."], "RF-02, CA-02a", cu2_001),
 ("CU2", "C-002", "Consulta con inventario vacío", "Mostrar mensaje de estado vacío (CA-02b).", "Base de datos sin productos.", ["1) Abrir la pantalla principal."], ["1) Se muestra \"Inventario vacío.\" y no se presenta tabla."], "RF-02, CA-02b", cu2_002),
 ("CU2", "C-003", "Consulta con fallo de lectura", "Comunicar un error explícito sin enmascararlo como vacío (CA-02c).", "Base de datos inaccesible (ruta inexistente).", ["1) Abrir la pantalla principal con la base de datos inaccesible."], ["1) Se muestra un mensaje de error claro.", "2) No se muestra \"Inventario vacío\".", "3) No se exponen detalles técnicos del motor."], "RF-02, CA-02c, RNF-03", cu2_003),
 ("CU3", "U-001", "Actualización exitosa del precio", "Modificar precio de $2.50 a $3.00 (CA-03a).", "2 productos registrados.", ["1) Presionar \"Editar\" en Cuaderno.", "2) Cambiar Precio a 3.00 y presionar \"Guardar\"."], ["1) El formulario carga los datos actuales.", "2) Mensaje de éxito y precio actualizado.", "3) Solo se modifica ese producto."], "RF-03, CA-03a", cu3_001),
 ("CU3", "U-002", "Actualización con datos inválidos", "Bloquear edición con precio \"abc\" (CA-03b).", "2 productos registrados.", ["1) Presionar \"Editar\" en Cuaderno.", "2) Ingresar Precio: abc y presionar \"Guardar\".", "3) Cancelar la edición y revisar la tabla."], ["1) Rechazo inmediato con mensaje en el campo.", "2) Los valores previos se mantienen."], "RF-03, RF-06, CA-03b", cu3_002),
 ("CU3", "U-003", "Actualización de producto eliminado concurrentemente", "Notificar la inexistencia del registro (CA-03c).", "Producto abierto en edición y eliminado desde otra sesión.", ["1) Presionar \"Editar\" en Cuaderno.", "2) Eliminar ese producto desde otra sesión.", "3) Presionar \"Guardar\" con un nuevo precio."], ["1) El sistema notifica que el producto ya no existe.", "2) El listado se actualiza."], "RF-03, CA-03c", cu3_003),
 ("CU4", "E-001", "Eliminación con confirmación", "Eliminar un producto previa confirmación modal (CA-04a).", "2 productos registrados.", ["1) Presionar \"Eliminar\" en Cuaderno.", "2) Confirmar en el diálogo modal."], ["1) Se muestra un diálogo de confirmación.", "2) Mensaje de éxito.", "3) El producto ya no figura; el otro permanece."], "RF-04, CA-04a", cu4_001),
 ("CU4", "E-002", "Cancelación de la eliminación", "No eliminar si el administrador cancela el diálogo.", "2 productos registrados.", ["1) Presionar \"Eliminar\" en Cuaderno.", "2) Presionar \"Cancelar\" en el diálogo."], ["1) El diálogo se cierra.", "2) El inventario conserva los 2 productos."], "RF-04", cu4_002),
 ("CU4", "E-003", "Eliminación de un registro inexistente", "Informar si el registro ya no existe al confirmar (CA-04b).", "Diálogo abierto y producto eliminado desde otra sesión.", ["1) Presionar \"Eliminar\" en Cuaderno.", "2) Eliminar ese producto desde otra sesión.", "3) Confirmar en el diálogo."], ["1) El sistema informa que el producto ya no existe.", "2) El listado se actualiza sin errores."], "RF-04, CA-04b", cu4_003),
 ("CU5", "B-001", "Filtro de bajo stock en el umbral", "Listar exactamente los productos con stock 4 y 5 con umbral 5 (CA-05a).", "Umbral = 5. Productos con stock 4, 5 y 6.", ["1) Presionar \"Ver bajo stock\".", "2) Revisar la lista."], ["1) Se muestra la vista de bajo stock.", "2) Se listan exactamente los productos con stock 4 y 5.", "3) El producto con stock 6 no aparece."], "RF-05, CA-05a, DP-01", cu5_001),
 ("CU5", "B-002", "Bajo stock sin coincidencias", "Notificar ausencia de alertas (CA-05b).", "Un producto con stock 6; umbral = 5.", ["1) Presionar \"Ver bajo stock\"."], ["1) Se notifica la ausencia de alertas.", "2) Se indica el estado vacío de la vista."], "RF-05, CA-05b", cu5_002),
 ("CU5", "B-003", "Producto eliminado deja de figurar en alertas", "Verificar la postcondición de RF-04 sobre RF-05.", "Productos con stock 4 y 5; vista de bajo stock abierta.", ["1) Eliminar el producto con stock 4 (CU-04).", "2) Revisar la lista de bajo stock."], ["1) La alerta lista solo el producto restante."], "RF-04, RF-05", cu5_003),
]


def main():
    for f in (DB,):
        if os.path.exists(f): os.remove(f)
    env = dict(os.environ, INVENTARIO_DB=DB, PORT="5055")
    s1 = subprocess.Popen([sys.executable, "app.py"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    env2 = dict(os.environ, INVENTARIO_DB="/ruta/inexistente/inv.db", PORT="5056")
    s2 = subprocess.Popen([sys.executable, "app.py"], env=env2, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try: requests.get(BASE); requests.get(BASE_ERR); break
            except Exception: time.sleep(0.2)
        res = []
        with sync_playwright() as p:
            br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1100, "height": 760}); pg = ctx.new_page()
            for sheet, cid, nombre, desc, pre, pasos, esp, refs, fn in CASOS:
                try:
                    r = fn(pg)
                    cumple = all(r.ok) and len(r.ok) > 0
                    obs = list(r.obs)
                    extra = getattr(r, "extra", {})
                except Exception as e:
                    r = None; cumple = False; obs = [f"Excepción durante la ejecución: {type(e).__name__}: {e}"]; extra = {}
                res.append(dict(sheet=sheet, id=cid, nombre=nombre, descripcion=desc, pre=pre, pasos=pasos, esperado=esp,
                                refs=refs, observado=obs, pasos_ok=(r.ok if r else []), cumple=cumple, extra=extra))
                print(("PASA " if cumple else "FALLA"), sheet, cid, nombre)
            br.close()
        json.dump(res, open(os.path.join(EV, "resultados_caja_negra.json"), "w"), ensure_ascii=False, indent=1)
    finally:
        s1.terminate(); s2.terminate()


if __name__ == "__main__":
    main()
