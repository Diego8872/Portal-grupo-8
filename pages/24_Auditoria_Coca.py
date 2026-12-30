"""Auditoría Coca: arma el Excel 'Auditoria' (IMPO y EXPO) desde los Excel del Sidom."""
import io
import math
import re
from datetime import datetime

import openpyxl
import pandas as pd
import streamlit as st
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.styles.colors import Color

COMUNES = ["REFERENCIA", "Destinación", "Fecha Oficialización", "[I] Item", "[I] Subitem",
           "[I] Cantidad", "[I] FOB Unit", "[I] FOB", "[I] NCM", "[I] Facturas",
           "Vendedor/Cliente", "Fecha emisión factura"]
COL_P = "MARCA-MODEL-OTRO -"

ENCABEZADOS = {
    "IMPO": ["Vendedor/Cliente", "Referencias", "Destinación", "Fecha Oficialización", "[I] NCM",
             "[I] Item", "[I] Subitem", "[I] Facturas", "Fecha de facturas", "[I] Cantidad",
             "[I] FOB Unit", "[I] FOB"],
    "EXPO": ["Vendedor/Cliente", "REF", "Destinación", "Fecha Oficialización", "[I] NCM",
             "[I] Item", "[I] Subitem", "[I] Facturas", "Fecha de facturas", "[I] Cantidad",
             "[I] FOB Unit", "[I] FOB"],
}
ANCHOS = {
    "IMPO": [54, 43, 18, 20, 17, 8, 11, 34, 18, 13, 13, 13],
    "EXPO": [35, 10, 18, 20, 17, 8, 11, 19, 18, 13, 13, 13],
}

CODIGO_D = re.compile(r"D-\d+(?:#\d+)?")
CODIGO_J = re.compile(r"J-\d+[a-z]?")
FECHA_FINAL = re.compile(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d+)$")

ROJO = PatternFill("solid", fgColor="FFFF9999")
AMARILLO = PatternFill("solid", fgColor="FFFFF2A8")


# ---------- lectura ----------
def leer_sidom(archivo, tipo):
    """Lee la primera hoja y devuelve una lista de dicts, ubicando columnas por nombre."""
    wb = openpyxl.load_workbook(archivo, read_only=True, data_only=True)
    filas = wb.worksheets[0].iter_rows(values_only=True)
    encabezado = [str(c).strip() if c is not None else "" for c in next(filas, [])]
    requeridas = COMUNES + ([COL_P] if tipo == "IMPO" else ["Aduana Destino/Salida"])
    faltan = [c for c in requeridas if c not in encabezado]
    if faltan:
        raise ValueError(f"El archivo no parece el Sidom {tipo}. Faltan columnas: {', '.join(faltan)}")
    datos = []
    for n, fila in enumerate(filas, start=2):
        if not any(v not in (None, "") for v in fila):
            continue
        registro = {nombre: fila[i] if i < len(fila) else None for i, nombre in enumerate(encabezado)}
        registro["_fila"] = n
        datos.append(registro)
    wb.close()
    return datos


# ---------- reglas ----------
def limpiar(valor):
    return " ".join(str(valor).split()) if valor not in (None, "") else None


def esta_truncada(valor):
    """El Sidom guardó la factura como número y Excel perdió dígitos."""
    if isinstance(valor, (int, float)):
        return abs(valor) >= 1e15
    return bool(re.fullmatch(r"\d(?:[.,]\d+)?E\+\d+", str(valor or "").strip(), re.I))


def interpretar_p(texto, fecha_o):
    """Devuelve (codigos, factura o None, fecha, avisos) según la columna P."""
    codigos = CODIGO_D.findall(texto)
    resto = CODIGO_D.sub("", texto).strip(" /-")
    if not resto:
        return codigos, None, fecha_o, []
    m = FECHA_FINAL.search(resto)
    if not m:
        return codigos, None, fecha_o, [("H", f"P sin fecha reconocible: '{texto}'. Se usó M y O")]
    factura = resto[: m.start()].strip(" /-") or None
    dia, mes, anio = m.group(1), m.group(2), m.group(3)
    fecha, avisos = fecha_o, []
    numero = int(anio) + 2000 if len(anio) == 2 else int(anio)
    try:
        if len(anio) not in (2, 4) or not 2025 <= numero <= 2100:
            raise ValueError
        fecha = datetime(numero, int(mes), int(dia))
        if len(anio) == 2:
            avisos.append(("I", f"Año de 2 dígitos en P: '{texto}'. Verificar la fecha"))
    except ValueError:
        avisos.append(("I", f"Fecha mal escrita en P: '{texto}'. Se usó la columna O"))
    return codigos, factura, fecha, avisos


def fila_impo(r):
    texto = str(r[COL_P] or "").strip()
    factura, fecha, avisos = None, r["Fecha emisión factura"], []
    if CODIGO_D.search(texto):
        codigos, factura, fecha, avisos = interpretar_p(texto, fecha)
        referencia = " ".join(codigos)
    else:
        referencia = limpiar(r["REFERENCIA"])
        avisos.append(("B", f"P sin código D ('{texto or 'vacía'}'). Se usó la columna C"))
    truncada = False
    if factura is None:
        factura = r["[I] Facturas"]
        truncada = esta_truncada(factura)
        if factura in (None, ""):
            avisos.append(("H", "Sin número de factura"))
    if fecha is None:
        avisos.append(("I", "Sin fecha de factura"))
    valores = [str(r["Vendedor/Cliente"] or "").strip() or None, referencia, r["Destinación"], r["Fecha Oficialización"],
               r["[I] NCM"], r["[I] Item"], r["[I] Subitem"], factura, fecha,
               r["[I] Cantidad"], r["[I] FOB Unit"], r["[I] FOB"]]
    return valores, avisos, truncada


def fila_expo(r):
    referencia = limpiar(r["REFERENCIA"])
    codigo = CODIGO_J.search(referencia or "")
    factura, fecha = r["[I] Facturas"], r["Fecha emisión factura"]
    avisos = []
    if not referencia:
        avisos += [("A", "Sin REFERENCIA"), ("B", "Sin REFERENCIA")]
    elif not codigo:
        avisos.append(("B", f"REFERENCIA sin número J: '{referencia}'"))
    if factura in (None, ""):
        avisos.append(("H", "Sin número de factura"))
    if fecha is None:
        avisos.append(("I", "Sin fecha de factura"))
    valores = [referencia, codigo.group(0) if codigo else None, r["Destinación"],
               r["Fecha Oficialización"], r["[I] NCM"], r["[I] Item"], r["[I] Subitem"], factura, fecha,
               r["[I] Cantidad"], r["[I] FOB Unit"], r["[I] FOB"]]
    return valores, avisos, esta_truncada(factura)


def procesar(datos, tipo):
    funcion = fila_impo if tipo == "IMPO" else fila_expo
    filas, avisos, pendientes = [], [], []
    for posicion, registro in enumerate(datos):
        valores, propios, truncada = funcion(registro)
        fila_salida = posicion + 2
        filas.append(valores)
        for columna, motivo in propios:
            avisos.append({"Solapa": tipo, "Fila auditoría": fila_salida,
                           "Fila Sidom": registro["_fila"], "Columna": columna, "Motivo": motivo})
        if truncada:
            pendientes.append({"Solapa": tipo, "Fila auditoría": fila_salida,
                               "Destinación": valores[2], "Item": valores[5], "Subitem": valores[6],
                               "Vendedor/Cliente": valores[0], "Fecha factura": valores[8],
                               "_original": valores[7]})
    return filas, avisos, pendientes


def validar_numero(texto, original):
    """Devuelve (numero limpio o None, mensaje de error)."""
    numero = (texto or "").strip().lstrip("'")
    if not numero:
        return None, None
    if not numero.isdigit():
        return None, "tiene que tener solo dígitos"
    try:
        referencia = float(str(original).replace(",", "."))
    except ValueError:
        return numero, None
    if not math.isclose(float(numero), referencia, rel_tol=1e-14):
        return None, "no coincide con lo que muestra el Sidom (revisar dígitos)"
    return numero, None


# ---------- salida ----------
def armar_excel(resultados, completadas, marcar):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    fino = Side(style="thin")
    for tipo in ("IMPO", "EXPO"):
        ws = wb.create_sheet(tipo)
        ws.append(ENCABEZADOS[tipo])
        for i, celda in enumerate(ws[1]):
            celda.fill = PatternFill("solid", fgColor=Color(theme=2, tint=0.0 if tipo == "IMPO" else -0.1))
            celda.font = Font(name="Calibri", size=11, color=Color(theme=1))
            celda.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            if tipo == "IMPO":
                celda.border = Border(left=fino, right=fino, top=fino, bottom=fino)
            ws.column_dimensions[celda.column_letter].width = ANCHOS[tipo][i]
        ws.freeze_panes = "A2"
        if tipo not in resultados:
            continue
        filas, avisos, pendientes = resultados[tipo]
        for valores in filas:
            ws.append(valores)
        for n in range(2, ws.max_row + 1):
            for columna in "DI":
                ws[f"{columna}{n}"].number_format = "dd/mm/yyyy"
            for columna in "KL":
                ws[f"{columna}{n}"].number_format = "#,##0.00"
        if marcar:
            for a in avisos:
                ws[f"{a['Columna']}{a['Fila auditoría']}"].fill = AMARILLO
        # Los pendientes se marcan siempre: nunca sale un número truncado.
        for p in pendientes:
            celda = ws[f"H{p['Fila auditoría']}"]
            numero = completadas.get((tipo, p["Fila auditoría"]))
            celda.value = numero or "COMPLETAR"
            celda.number_format = "@"
            if not numero:
                celda.fill = ROJO
        ws.auto_filter.ref = f"A1:L{ws.max_row}"
    wb.properties.creator = ""
    wb.properties.lastModifiedBy = ""
    salida = io.BytesIO()
    wb.save(salida)
    return salida.getvalue()


@st.cache_data(show_spinner="Leyendo el Sidom…")
def cargar(contenido, tipo):
    return procesar(leer_sidom(io.BytesIO(contenido), tipo), tipo)


# ---------- pantalla ----------
def main():
    st.title("📋 Auditoría Coca")
    st.caption("Subí los Excel del Sidom y descargá la auditoría armada (IMPO y EXPO).")

    columnas = st.columns(2)
    archivos = {
        "IMPO": columnas[0].file_uploader("Sidom IMPO", type=["xlsx"], key="aud_impo"),
        "EXPO": columnas[1].file_uploader("Sidom EXPO", type=["xlsx"], key="aud_expo"),
    }

    resultados = {}
    for tipo, archivo in archivos.items():
        if archivo is None:
            continue
        try:
            resultados[tipo] = cargar(archivo.getvalue(), tipo)
        except Exception as error:
            st.error(f"{tipo}: {error}")
            return
    if not resultados:
        st.info("Podés subir los dos o uno solo.")
        return

    for columna, tipo in zip(st.columns(2), ("IMPO", "EXPO")):
        if tipo in resultados:
            filas = resultados[tipo][0]
            total = sum(f[11] for f in filas if isinstance(f[11], (int, float)))
            columna.metric(f"{tipo}: {len(filas)} filas", f"FOB {total:,.2f}")

    pendientes = [p for r in resultados.values() for p in r[2]]
    completadas, faltan = {}, 0
    if pendientes:
        st.subheader("🔴 Facturas para completar a mano")
        st.write("El Sidom exportó estos números truncados. Buscá el número completo y pegalo "
                 "en la última columna.")
        tabla = pd.DataFrame(pendientes).drop(columns="_original")
        tabla["Número completo"] = ""
        clave = "aud_tabla_" + "_".join(a.file_id for a in archivos.values() if a is not None)
        editada = st.data_editor(
            tabla, hide_index=True, key=clave,
            disabled=[c for c in tabla.columns if c != "Número completo"],
            column_config={"Número completo": st.column_config.TextColumn()},
        )
        for p, texto in zip(pendientes, editada["Número completo"]):
            texto = texto if isinstance(texto, str) else ""
            numero, error = validar_numero(texto, p["_original"])
            if numero:
                completadas[(p["Solapa"], p["Fila auditoría"])] = numero
            else:
                faltan += 1
                if error:
                    st.error(f"{p['Solapa']} fila {p['Fila auditoría']}: el número {error}.")

    avisos = [a for r in resultados.values() for a in r[1]]
    marcar = True
    if avisos:
        with st.expander(f"🟡 Casos para revisar ({len(avisos)} celdas)"):
            st.dataframe(pd.DataFrame(avisos), hide_index=True)
        marcar = st.checkbox("Marcar en amarillo los casos para revisar", value=True)

    if faltan:
        st.warning(f"Quedan {faltan} factura(s) sin completar: van en rojo con la leyenda COMPLETAR.")
    st.download_button(
        "⬇️ Descargar Auditoria.xlsx",
        data=armar_excel(resultados, completadas, marcar),
        file_name="Auditoria.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
    )


main()
