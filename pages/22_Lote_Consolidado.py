import io
import re
from datetime import datetime

import openpyxl
import pandas as pd
import pdfplumber
import streamlit as st

# ═══════════════════════════════════════════════════════════════
# LÓGICA
# ═══════════════════════════════════════════════════════════════


def num_us(s):
    """'3,043.59' -> 3043.59"""
    return float(str(s).replace("$", "").replace(",", "").strip())


def num_eu(s):
    """'1.605,33' -> 1605.33"""
    return float(str(s).replace(".", "").replace(",", ".").strip())


def fecha_ddmmyyyy(d, m, y):
    return f"{int(d):02d}-{int(m):02d}-{int(y):04d}"


MESES = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
         "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}


def _buscar(pat, t, flags=re.M):
    m = re.search(pat, t, flags)
    return m


def _fecha(m, orden="dmy"):
    """m: match con 3 grupos numéricos. orden: 'dmy' (día/mes/año) o 'mdy' (mes/día/año). None si no hay match."""
    if not m:
        return None
    a, b, c = m.group(1), m.group(2), m.group(3)
    return fecha_ddmmyyyy(a, b, c) if orden == "dmy" else fecha_ddmmyyyy(b, a, c)


def leer_texto(data: bytes) -> str:
    out = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for p in pdf.pages:
            out.append(p.extract_text(layout=True) or "")
    return "\n".join(out)


def leer_ocr(data: bytes) -> str:
    """Para PDF escaneados (sin texto). Requiere tesseract y poppler en el servidor."""
    try:
        import pytesseract
        from pdf2image import convert_from_bytes
        return "\n".join(pytesseract.image_to_string(im, config="--psm 6")
                         for im in convert_from_bytes(data, dpi=300))
    except Exception:
        return ""


def _item(mat, desc, qty, unit, total, nro, fecha, po=None):
    d = re.sub(r"\s+", " ", desc).strip() if desc else None
    return dict(material=int(mat), descripcion=d or None, cantidad=qty, unitario=unit, total=total,
                factura=nro, fecha=fecha, po=norm_po(po))


def parse_givaudan(t):
    m = _buscar(r"Number\s+Date\s+Page\s*\n\s*(\d+)\s+(\d{1,2})\s+([A-Za-z]{3})\s+(\d{4})", t)
    nro = m.group(1) if m else None
    fecha = fecha_ddmmyyyy(m.group(2), MESES[m.group(3).lower()], m.group(4)) if m else None
    items = []
    for mm in re.finditer(r"^\s*(\d{7})\s+([\d.,]+)\s*KG\s+([\d.,]+)\s+([\d.,]+)\s*$", t, re.M):
        resto = t[mm.end():]
        d = re.search(r"Sales number:[^\n]*\n(.*?)Custom Tariff", resto, re.S)
        previo = re.findall(r"^\s*\d+\s*/\s*\d+\s*/\s*\d+\s+\d{1,2}\s+\w{3}\s+\d{4}\s+(\d{10})", t[:mm.start()], re.M)
        items.append(_item(mm.group(1), d.group(1) if d else None, num_eu(mm.group(2)), num_eu(mm.group(3)),
                           num_eu(mm.group(4)), nro, fecha, previo[-1] if previo else None))
    return items


_CORTE_APOPKA = ("These commodities", "SUBJECT TO", "Confidential", "The Title", "Subtotal", "Grand Total",
                 "*****", "PRICES SUBJECT", "Commercial Invoice", "Material", "Number")


def parse_apopka(t):
    n = _buscar(r"Invoice Number\s+(\d+)", t)
    nro = n.group(1) if n else None
    fecha = _fecha(_buscar(r"Invoice Date\s+(\d{2})\.(\d{2})\.(\d{4})", t))
    lineas = t.split("\n")
    pat = re.compile(r"^\s*(\d{7})\s+(\d{7})\s+(.+?)\s+(\d+)\s+([\d,.]+)\s+([\d,.]+)\s+KG\s+([\d,.]+)\s+([\d,.]+)\s+([\d,.]+)\s*$")
    idx = [i for i, ln in enumerate(lineas) if pat.match(ln)]
    items = []
    for k, i in enumerate(idx):
        m = pat.match(lineas[i])
        fin = idx[k + 1] if k + 1 < len(idx) else len(lineas)
        bloque = lineas[i + 1:fin]
        # descripción: líneas siguientes hasta el primer renglón numérico / PO / pie de página
        desc = [m.group(3)]
        for nx in bloque[:3]:
            s_ = nx.strip()
            if not s_ or re.fullmatch(r"[\d\s]+", s_) or s_.startswith("PO#") or s_.startswith(_CORTE_APOPKA):
                break
            desc.append(s_)
        # el PO puede quedar en la página siguiente (el renglón se corta al cambiar de hoja)
        po = None
        for nx in bloque:
            pm = re.search(r"PO#\s*(\d{10})", nx)
            if pm:
                po = pm.group(1)
                break
        # mismo material con distintos PO en una factura: son renglones distintos, no se descartan
        items.append(_item(m.group(2), " ".join(desc), num_us(m.group(5)), num_us(m.group(8)),
                           num_us(m.group(9)), nro, fecha, po))
    return items


def parse_stepan(t):
    n = _buscar(r"Invoice N\S*\s+(\d+)", t)
    nro = n.group(1) if n else None
    fecha = _fecha(_buscar(r"Invoice Date:\s*(\d{2})/(\d{2})/(\d{4})", t), "mdy")
    po = _buscar(r"ORDER REF:\s*(\d{10})", t)
    items = []
    for m in re.finditer(r"^\s*\d+\s+(.+?)\s+(\d{7})\s+([\d,]+)\s+([\d.]+)\s*/KG\s+([\d,]+\.\d+)\s*$", t, re.M):
        mat = re.search(r"^\s*(\d{7})\.", t[m.end():], re.M)
        if not mat:
            continue
        items.append(_item(mat.group(1), m.group(1), num_us(m.group(3)), num_us(m.group(4)),
                           num_us(m.group(5)), nro, fecha, po.group(1) if po else None))
    return items


def parse_cvista(t):
    h = _buscar(r"^\s*(\d+)\s+(\d{2})/(\d{2})/(\d{4})\s+(\d+)\s*$", t)  # SO  fecha  invoice
    nro = h.group(5) if h else None
    fecha = fecha_ddmmyyyy(h.group(3), h.group(2), h.group(4)) if h else None
    po = _buscar(r"^\s*(\d{10})\s+.*Net\s*\d+", t)
    items = []
    for m in re.finditer(r"^\s*\S+\s+(.+?)\s+\S+\s+([\d,.]+)\s+KG\s+\$([\d,.]+)\s+\$([\d,.]+)\s*$", t, re.M):
        mat = re.search(r"Cust\. Item No:\s*(\d{7})", t[m.end():])
        if not mat:
            continue
        items.append(_item(mat.group(1), m.group(1), num_us(m.group(2)), num_us(m.group(3)),
                           num_us(m.group(4)), nro, fecha, po.group(1) if po else None))
    return items


def parse_ungerer(t):
    n = _buscar(r"^\s*(\d{5,8})\s*$", t)
    nro = n.group(1) if n else None
    fecha = _fecha(_buscar(r"(\d{2})/(\d{2})/(\d{4})\s+OCEAN", t), "mdy")
    po = _buscar(r"PO:\s*(\d{10})", t)
    items = []
    for m in re.finditer(r"^\s*([\d,.]+)\s+(\d{7})\s+(.+?)\s+\d+X[\d.]+\s*KG\s*/?\s+\$([\d,.]+)\s*KG\s+\$([\d,.]+)\s*$", t, re.M):
        items.append(_item(m.group(2), m.group(3), num_us(m.group(1)), num_us(m.group(4)),
                           num_us(m.group(5)), nro, fecha, po.group(1) if po else None))
    return items


def parse_berje(t):
    n = _buscar(r"Order #\s*No:\s*(\S+)", t)
    nro = n.group(1) if n else None
    fecha = _fecha(_buscar(r"Invoice Date:\s*(\d{1,2})/(\d{1,2})/(\d{4})", t), "mdy")
    po = _buscar(r"^\s*(\d{10})\s+.*(?:OCEAN|AIR)", t)
    lineas = t.split("\n")
    items = []
    for i, ln in enumerate(lineas):
        m = re.match(r"^\s*(\d{7})\s+(\S+)\s+([\d,.]+)\s+KG\s+.*?\$([\d,.]+)\s+\$([\d,.]+)\s*$", ln)
        if m:
            desc = next((x.strip() for x in lineas[i + 1:i + 4] if x.strip()), "")
            items.append(_item(m.group(1), desc, num_us(m.group(3)), num_us(m.group(4)),
                               num_us(m.group(5)), nro, fecha, po.group(1) if po else None))
    return items


def parse_symrise(t):
    n = _buscar(r"Commercial Invoice\s*-\s*(\d+)", t)
    nro = n.group(1) if n else None
    fecha = _fecha(_buscar(r"Invoice Creation Date:\s*(\d{2})/(\d{2})/(\d{4})", t), "mdy")
    cab = list(re.finditer(r"^\W*\d{2}\s+\d+\s+(.+?)\s+([\d,]*\.?\d+)\s*KG\s*$", t, re.M))
    items = []
    for i, m in enumerate(cab):
        bloque = t[m.end(): cab[i + 1].start() if i + 1 < len(cab) else len(t)]
        mat = re.search(r"material number:\s*(\d{7})", bloque)
        if not mat:
            continue
        po = re.search(r"Customer PO Number:\s*(\d{10})", bloque)
        pr = re.search(r"Price\s+([\d,]+\.\d+)\s+USD\s*/\s*([\d,]+)\s*KG\s+([\d,]+\.\d+)\s+USD", bloque)
        unit = num_us(pr.group(1)) / num_us(pr.group(2)) if pr else None
        total = num_us(pr.group(3)) if pr else None
        items.append(_item(mat.group(1), m.group(1), num_us(m.group(2)), unit, total, nro, fecha,
                           po.group(1) if po else None))
    return items


def parse_kensing(t):
    n = _buscar(r"Invoice Number\s*-\s*(\d+)", t)
    nro = n.group(1) if n else None
    fecha = _fecha(_buscar(r"Invoice Date\s*-\s*(\d{2})/(\d{2})/(\d{4})", t), "mdy")
    po = _buscar(r"PO No\s*-\s*(\d{10})", t)
    items = []
    # ITEM  MATERIAL  DESCRIPCION  CMIR(código Coca)  QTY  UOM  PRECIO UNIT  PRECIO UOM  MONEDA  VALOR
    for m in re.finditer(r"^\s*\d+\s+\d+\s+(.+?)\s+(\d{7})\s+([\d,.]+)\s+KG\s+([\d,.]+)\s+(\d+)\s*/\s*KG\s+USD\s+([\d,.]+)\s*$", t, re.M):
        items.append(_item(m.group(2), m.group(1), num_us(m.group(3)), num_us(m.group(4)) / num_us(m.group(5)),
                           num_us(m.group(6)), nro, fecha, po.group(1) if po else None))
    return items


PARSERS = [
    ("Givaudan", lambda t: "Givaudan" in t and "Net quantity" in t, parse_givaudan),
    ("Flavor Manufacturing Apopka", lambda t: "Flavor Manufacturing Apopka" in t, parse_apopka),
    ("Stepan", lambda t: "Stepan Specialty" in t, parse_stepan),
    ("Cvista", lambda t: "Cvista" in t, parse_cvista),
    ("Ungerer", lambda t: "UNGERER" in t.upper(), parse_ungerer),
    ("Berje", lambda t: "Berje Inc" in t, parse_berje),
    ("Symrise", lambda t: "symrise" in t.lower(), parse_symrise),
    ("Kensing", lambda t: "Kensing" in t, parse_kensing),
]


def _analizar(t):
    """Devuelve (proveedor, items, error) para un texto de factura; proveedor None si no se reconoce."""
    for prov, detecta, parser in PARSERS:
        if detecta(t):
            try:
                return prov, parser(t), None
            except Exception as e:
                return prov, [], str(e)
    return None, [], None


def leer_facturas(archivos):
    """archivos: lista de (nombre, bytes). Devuelve (items, avisos)."""
    items, avisos = [], []
    for nombre, data in archivos:
        try:
            t = leer_texto(data)
        except Exception as e:
            avisos.append(f"{nombre}: no se pudo leer el PDF ({e})")
            continue
        prov, r, err = _analizar(t)
        if not r:  # sin texto útil: probablemente un PDF escaneado -> OCR
            t2 = leer_ocr(data)
            if t2.strip():
                prov2, r2, err2 = _analizar(t2)
                if r2 or prov is None:
                    prov, r, err = prov2, r2, err2
                    if r2:
                        avisos.append(f"{nombre}: PDF escaneado, leído por OCR. Verificar los datos.")
        if prov is None:
            avisos.append(f"{nombre}: formato de factura no reconocido (se ignoró)")
            continue
        if err:
            avisos.append(f"{nombre}: formato {prov} reconocido pero falló la lectura ({err})")
        elif not r:
            avisos.append(f"{nombre}: formato {prov} reconocido pero no se detectaron artículos")
        for x in r:
            x["archivo"] = nombre
            x["proveedor"] = prov
        items += r
    return items, avisos


def norm_po(x):
    """PO como texto de 10 dígitos: tolera espacios, números con decimales o texto alrededor."""
    if x is None:
        return None
    if isinstance(x, (int, float)):
        x = str(int(x))
    m = re.search(r"\d{10}", str(x).replace(" ", "").replace("\xa0", ""))
    return m.group(0) if m else None


def leer_prearmado(data):
    ws = openpyxl.load_workbook(io.BytesIO(data), data_only=True).active
    filas = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r[2] in (None, ""):
            continue
        filas.append(dict(po=norm_po(r[0]), d=str(r[1]).strip(), material=int(float(r[2])),
                          vendedor=r[3], exp=str(r[4] or "").strip()))
    return filas


def leer_listado(data):
    ws = openpyxl.load_workbook(io.BytesIO(data), data_only=True).active
    ncm = {}
    for r in ws.iter_rows(min_row=2, values_only=True):
        try:
            k = int(float(r[0]))
        except (TypeError, ValueError):
            continue
        v = r[1]
        if k not in ncm or (str(ncm[k]).startswith("#") and v and not str(v).startswith("#")):
            ncm[k] = v
    return ncm


ENCABEZADOS = ["", "Articulo", "Descripcion", "NCM", "Cantidad", "Unitario", "Total", "Origen", "Proced,",
               "Unid,Venta", "Marca", "Modelo", "PN", "Marca/Modelo/Otro", "LPCOVUCE0028TXT", "LPCOVUCE0029TXT"]
ANCHOS = [11.44, 8.0, 44.33, 15.33, 8.55, 8.0, 8.0, 6.78, 7.44, 10.78, 10.44, 8.0, 7.0, 28.11, 17.11, 17.11]


def crear_excel(filas):
    """Genera el LOTE BC US desde cero (misma estructura que la plantilla: hoja Hoja1, columnas A a P)."""
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.styles.colors import Color
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Hoja1"
    lado = Side(style="thin")
    borde = Border(left=lado, right=lado, top=lado, bottom=lado)
    centro = Alignment(horizontal="center")
    relleno = PatternFill("solid", fgColor=Color(theme=3, tint=0.7999816888943144))
    for j, (h, w) in enumerate(zip(ENCABEZADOS, ANCHOS), 1):
        c = ws.cell(row=1, column=j, value=h or None)
        c.font, c.fill, c.alignment, c.border = Font(name="Calibri", size=11, bold=True), relleno, centro, borde
        ws.column_dimensions[c.column_letter].width = w
    for i, r in enumerate(filas, 2):
        for j in range(1, 17):
            c = ws.cell(row=i, column=j)
            c.font, c.alignment, c.border = Font(name="Calibri", size=11), centro, borde
            v = r.get(c.column_letter)
            if v is not None:
                c.value = v
        ws[f"E{i}"].number_format = "#,##0.###"
        ws[f"M{i}"].number_format = "#,##0.###"
        ws[f"G{i}"].number_format = "#,##0.00"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def armar_lote(pre, ncm, facturas):
    """Una fila por cada fila del pre armado (sin unificar repetidos).
    Devuelve (bytes del Excel, DataFrame de vista previa, avisos)."""
    avisos = []
    pendientes = list(facturas)  # cada renglón de factura se usa una sola vez
    filas = []
    for p in pre:
        mat = p["material"]
        etiqueta = f"Material {mat} ({p['d']})"
        po = norm_po(p["po"])
        f = next((x for x in pendientes if x["material"] == mat and po and x["po"] == po), None)
        if f is None and po:
            # el material no figura con ese PO: se busca por PO
            f = next((x for x in pendientes if x["po"] == po), None)
            if f is not None:
                avisos.append(f"{etiqueta}: no se encontró el material en las facturas; se identificó por PO {po} "
                              f"(factura {f['factura']}, material en la factura: {f['material']}). Verificar.")
        if f is None:
            cand = [x for x in pendientes if x["material"] == mat]
            if cand:
                f = cand[0]
                avisos.append(f"{etiqueta}: el PO {po or 'del pre armado'} no coincide con ninguna factura; "
                              f"se tomó la factura {f['factura']} (PO {f['po'] or 'no leído'}) por el material. Verificar.")
        if f is not None:
            pendientes.remove(f)

        n = ncm.get(mat)
        if n is None or str(n).startswith("#"):
            avisos.append(f"{etiqueta}: sin NCM en el listado de importación; quedó vacío.")
            n = None
        e = p["exp"].upper()
        base = dict(B=mat, D=n, J=1, L=mat,
                    O=p["exp"] if e.startswith("EX") else None,
                    P=p["exp"] if e.startswith("CE") else None)
        if f is None:
            avisos.append(f"{etiqueta}: está en el pre armado pero no se encontró en ninguna factura; "
                          f"se cargó solo lo del pre armado (el resto quedó vacío).")
            filas.append(dict(base, C=None, E=None, F=None, G=None, M=None, N=p["d"]))
            continue

        for campo, clave in [("descripción", "descripcion"), ("cantidad", "cantidad"), ("valor unitario", "unitario"),
                             ("total", "total"), ("número de factura", "factura"), ("fecha", "fecha")]:
            if f[clave] is None:
                avisos.append(f"{etiqueta}: no se pudo leer {campo} en {f['archivo']}; quedó vacío.")
        unit = f["unitario"]
        if unit is not None and f["cantidad"] is not None and f["total"] is not None \
                and abs(f["cantidad"] * unit - f["total"]) > 0.05:
            avisos.append(f"{etiqueta}: discrepancia en el valor unitario de {f['archivo']} (cantidad × unitario = "
                          f"{f['cantidad'] * unit:,.4f} vs total {f['total']:,.2f}); unitario dejado en blanco.")
            unit = None
        filas.append(dict(base, C=f["descripcion"], E=f["cantidad"], F=unit, G=f["total"], M=f["cantidad"],
                          N=f"{p['d']}//{f['factura'] or ''}//{f['fecha'] or ''}"))
    for f in pendientes:
        avisos.append(f"Material {f['material']} figura en la factura {f['factura']} ({f['archivo']}) "
                      f"pero no está en el pre armado (no se cargó).")
    filas.sort(key=lambda r: str(r["D"] or ""))

    data = crear_excel(filas)
    cols = {"B": "Articulo", "C": "Descripcion", "D": "NCM", "E": "Cantidad", "F": "Unitario", "G": "Total",
            "J": "Unid,Venta", "L": "Modelo", "M": "PN", "N": "Marca/Modelo/Otro",
            "O": "LPCOVUCE0028TXT", "P": "LPCOVUCE0029TXT"}
    df = pd.DataFrame(filas).rename(columns=cols)[list(cols.values())] if filas else pd.DataFrame()
    return data, df, avisos


# ═══════════════════════════════════════════════════════════════
# INTERFAZ
# ═══════════════════════════════════════════════════════════════
if "k" not in st.session_state:
    st.session_state["k"] = 0
k = st.session_state["k"]  # al cambiar k se vacían todos los campos y archivos


def nuevo_analisis():
    st.session_state["lc"] = None
    st.session_state["k"] += 1


st.title("📦 Lote Consolidado")
st.caption("Genera el LOTE BC US (importación Coca-Cola) desde las facturas, el pre armado y el listado de importación.")

referencia = st.text_input("Referencia (nombre del archivo de salida)", key=f"ref_{k}",
                           placeholder="Ej: W41 BC US").strip()
ref_archivo = re.sub(r'[\\/:*?"<>|]+', "-", referencia)

f_pdfs = st.file_uploader("Facturas / Invoices (PDF, varios)", type=["pdf", "PDF"],
                          accept_multiple_files=True, key=f"pdfs_{k}")
c3, c4 = st.columns(2)
with c3:
    f_pre = st.file_uploader("Pre armado (Excel)", type=["xlsx"], key=f"pre_{k}")
with c4:
    f_list = st.file_uploader("Listado de importación (Excel)", type=["xlsx", "xlsm"], key=f"list_{k}")

faltan = [n for n, f in [("Pre armado", f_pre), ("Listado de importación", f_list)] if not f]
if not f_pdfs:
    faltan.append("Facturas PDF")
if not referencia:
    faltan.append("Referencia")
if faltan:
    st.info("Falta completar: " + ", ".join(faltan))

b1, b2, b3 = st.columns([2, 1, 1])
generar = b1.button("Generar LOTE", type="primary", use_container_width=True, disabled=bool(faltan))
detener = b2.button("⏹ Detener", use_container_width=True,
                    help="Corta el proceso en curso. Los archivos cargados se mantienen.")
b3.button("🔄 Nuevo análisis", use_container_width=True, on_click=nuevo_analisis,
          help="Borra todo (referencia, archivos y resultado) para empezar de cero.")

if detener:
    # tocar cualquier botón durante el proceso interrumpe la ejecución; acá se limpia el resultado
    st.session_state["lc"] = None
    st.warning("Proceso detenido. No se generó ningún archivo.")
    st.stop()

if generar:
    with st.spinner("Procesando..."):
        try:
            items, av1 = leer_facturas([(f.name, f.getvalue()) for f in f_pdfs])
            pre = leer_prearmado(f_pre.getvalue())
            ncm = leer_listado(f_list.getvalue())
            data, df, av2 = armar_lote(pre, ncm, items)
            resumen = (pd.DataFrame(items).fillna({"factura": "", "fecha": ""})
                       .groupby(["archivo", "proveedor", "factura", "fecha"], as_index=False)
                       .agg(articulos=("material", "count"), total=("total", "sum"))
                       if items else pd.DataFrame())
            st.session_state["lc"] = dict(data=data, df=df, avisos=av1 + av2, n_items=len(items),
                                          n_pre=len(pre), resumen=resumen, nombre=f"LOTE_{ref_archivo}.xlsx")
        except Exception as e:
            st.session_state["lc"] = None
            st.error(f"Error al procesar: {e}")

r = st.session_state.get("lc")
if r:
    df = r["df"]
    m1, m2, m3 = st.columns(3)
    m1.metric("Artículos en el pre armado", r["n_pre"])
    m2.metric("Artículos leídos de facturas", r["n_items"])
    m3.metric("Total (USD)", f"{df['Total'].sum():,.2f}" if len(df) else "0")
    if r["avisos"]:
        st.warning("**Para revisar:**\n\n" + "\n".join(f"- {a}" for a in r["avisos"]))
    else:
        st.success("Todo cruzó sin avisos.")
    st.dataframe(df, use_container_width=True, hide_index=True)
    with st.expander("Facturas leídas (control de totales contra cada PDF)"):
        st.dataframe(r["resumen"], use_container_width=True, hide_index=True)
    st.download_button(f"⬇️ Descargar {r['nombre']}", r["data"], file_name=r["nombre"],
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       type="primary", use_container_width=True)
