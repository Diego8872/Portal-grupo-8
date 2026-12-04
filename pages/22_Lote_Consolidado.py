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


def leer_texto(data: bytes) -> str:
    out = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for p in pdf.pages:
            out.append(p.extract_text(layout=True) or "")
    return "\n".join(out)


def _item(mat, desc, qty, unit, total, nro, fecha):
    return dict(material=int(mat), descripcion=re.sub(r"\s+", " ", desc).strip(),
                cantidad=qty, unitario=unit, total=total, factura=nro, fecha=fecha)


def parse_givaudan(t):
    m = re.search(r"Number\s+Date\s+Page\s*\n\s*(\d+)\s+(\d{1,2})\s+([A-Za-z]{3})\s+(\d{4})", t)
    nro = m.group(1)
    fecha = fecha_ddmmyyyy(m.group(2), MESES[m.group(3).lower()], m.group(4))
    items = []
    # renglón: material  cantidad KG  precio  importe
    for mm in re.finditer(r"^\s*(\d{7})\s+([\d.,]+)\s*KG\s+([\d.,]+)\s+([\d.,]+)\s*$", t, re.M):
        resto = t[mm.end():]
        d = re.search(r"Sales number:[^\n]*\n(.*?)Custom Tariff", resto, re.S)
        desc = d.group(1) if d else ""
        items.append(_item(mm.group(1), desc, num_eu(mm.group(2)), num_eu(mm.group(3)),
                           num_eu(mm.group(4)), nro, fecha))
    return items


def parse_apopka(t):
    nro = re.search(r"Invoice Number\s+(\d+)", t).group(1)
    f = re.search(r"Invoice Date\s+(\d{2})\.(\d{2})\.(\d{4})", t)
    fecha = fecha_ddmmyyyy(f.group(1), f.group(2), f.group(3))
    lineas = t.split("\n")
    items, vistos = [], set()
    pat = re.compile(r"^\s*(\d{7})\s+(\d{7})\s+(.+?)\s+(\d+)\s+([\d,.]+)\s+([\d,.]+)\s+KG\s+([\d,.]+)\s+([\d,.]+)\s+([\d,.]+)\s*$")
    for i, ln in enumerate(lineas):
        m = pat.match(ln)
        if not m:
            continue
        desc = [m.group(3)]
        for nx in lineas[i + 1:i + 4]:
            s = nx.strip()
            if not s or re.fullmatch(r"[\d\s]+", s) or s.startswith("PO#"):
                break
            desc.append(s)
        clave = (m.group(2), nro)
        if clave in vistos:
            continue
        vistos.add(clave)
        items.append(_item(m.group(2), " ".join(desc), num_us(m.group(5)), num_us(m.group(8)),
                           num_us(m.group(9)), nro, fecha))
    return items


def parse_stepan(t):
    nro = re.search(r"Invoice N\S*\s+(\d+)", t).group(1)
    f = re.search(r"Invoice Date:\s*(\d{2})/(\d{2})/(\d{4})", t)  # MM/DD/YYYY
    fecha = fecha_ddmmyyyy(f.group(2), f.group(1), f.group(3))
    items = []
    for m in re.finditer(r"^\s*\d+\s+(.+?)\s+(\d{7})\s+([\d,]+)\s+([\d.]+)\s*/KG\s+([\d,]+\.\d+)\s*$", t, re.M):
        resto = t[m.end():]
        mat = re.search(r"^\s*(\d{7})\.", resto, re.M)
        if not mat:
            continue
        items.append(_item(mat.group(1), m.group(1), num_us(m.group(3)), num_us(m.group(4)),
                           num_us(m.group(5)), nro, fecha))
    return items


def parse_cvista(t):
    h = re.search(r"^\s*(\d+)\s+(\d{2})/(\d{2})/(\d{4})\s+(\d+)\s*$", t, re.M)  # SO  fecha  invoice
    nro = h.group(5)
    fecha = fecha_ddmmyyyy(h.group(3), h.group(2), h.group(4))
    items = []
    for m in re.finditer(r"^\s*\S+\s+(.+?)\s+\S+\s+([\d,.]+)\s+KG\s+\$([\d,.]+)\s+\$([\d,.]+)\s*$", t, re.M):
        mat = re.search(r"Cust\. Item No:\s*(\d{7})", t[m.end():])
        if not mat:
            continue
        items.append(_item(mat.group(1), m.group(1), num_us(m.group(2)), num_us(m.group(3)),
                           num_us(m.group(4)), nro, fecha))
    return items


def parse_ungerer(t):
    nro = re.search(r"^\s*(\d{5,8})\s*$", t, re.M).group(1)
    f = re.search(r"(\d{2})/(\d{2})/(\d{4})\s+OCEAN", t)  # MM/DD/YYYY
    fecha = fecha_ddmmyyyy(f.group(2), f.group(1), f.group(3))
    items = []
    for m in re.finditer(r"^\s*([\d,.]+)\s+(\d{7})\s+(.+?)\s+\d+X[\d.]+\s*KG\s*/?\s+\$([\d,.]+)\s*KG\s+\$([\d,.]+)\s*$", t, re.M):
        items.append(_item(m.group(2), m.group(3), num_us(m.group(1)), num_us(m.group(4)),
                           num_us(m.group(5)), nro, fecha))
    return items


def parse_berje(t):
    nro = re.search(r"Order #\s*No:\s*(\S+)", t).group(1)
    f = re.search(r"Invoice Date:\s*(\d{1,2})/(\d{1,2})/(\d{4})", t)  # M/D/YYYY
    fecha = fecha_ddmmyyyy(f.group(2), f.group(1), f.group(3))
    lineas = t.split("\n")
    items = []
    for i, ln in enumerate(lineas):
        m = re.match(r"^\s*(\d{7})\s+(\S+)\s+([\d,.]+)\s+KG\s+.*?\$([\d,.]+)\s+\$([\d,.]+)\s*$", ln)
        if m:
            desc = next((x.strip() for x in lineas[i + 1:i + 4] if x.strip()), "")
            items.append(_item(m.group(1), desc, num_us(m.group(3)), num_us(m.group(4)),
                               num_us(m.group(5)), nro, fecha))
    return items


PARSERS = [
    ("Givaudan", lambda t: "Givaudan" in t and "Net quantity" in t, parse_givaudan),
    ("Flavor Manufacturing Apopka", lambda t: "Flavor Manufacturing Apopka" in t, parse_apopka),
    ("Stepan", lambda t: "Stepan Specialty" in t, parse_stepan),
    ("Cvista", lambda t: "Cvista" in t, parse_cvista),
    ("Ungerer", lambda t: "UNGERER" in t.upper(), parse_ungerer),
    ("Berje", lambda t: "Berje Inc" in t, parse_berje),
]


def leer_facturas(archivos):
    """archivos: lista de (nombre, bytes). Devuelve (items, avisos)."""
    items, avisos = [], []
    for nombre, data in archivos:
        try:
            t = leer_texto(data)
        except Exception as e:
            avisos.append(f"{nombre}: no se pudo leer el PDF ({e})")
            continue
        for prov, detecta, parser in PARSERS:
            if detecta(t):
                try:
                    r = parser(t)
                except Exception as e:
                    avisos.append(f"{nombre}: formato {prov} reconocido pero falló la lectura ({e})")
                    break
                if not r:
                    avisos.append(f"{nombre}: formato {prov} reconocido pero no se detectaron artículos")
                for x in r:
                    x["archivo"] = nombre
                    x["proveedor"] = prov
                items += r
                break
        else:
            avisos.append(f"{nombre}: formato de factura no reconocido (se ignoró)")
    return items, avisos


def leer_prearmado(data):
    ws = openpyxl.load_workbook(io.BytesIO(data), data_only=True).active
    filas = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r[2] in (None, ""):
            continue
        filas.append(dict(po=r[0], d=str(r[1]).strip(), material=int(float(r[2])),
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


def armar_lote(plantilla, pre, ncm, facturas):
    """Devuelve (bytes del Excel, DataFrame de vista previa, avisos)."""
    avisos = []
    por_mat = {}
    for f in facturas:
        if f["material"] in por_mat:
            avisos.append(f"Material {f['material']} aparece en más de una factura "
                          f"({por_mat[f['material']]['factura']} y {f['factura']}): se usó la primera.")
            continue
        por_mat[f["material"]] = f
    usados = set()
    filas = []
    for p in pre:
        mat = p["material"]
        f = por_mat.get(mat)
        if f is None:
            avisos.append(f"Material {mat} ({p['d']}) está en el pre armado pero no se encontró en ninguna factura.")
            continue
        usados.add(mat)
        n = ncm.get(mat)
        if n is None or str(n).startswith("#"):
            avisos.append(f"Material {mat}: sin NCM en el listado de importación.")
            n = ""
        if abs(f["cantidad"] * f["unitario"] - f["total"]) > 0.05:
            avisos.append(f"Material {mat}: cantidad × unitario ({f['cantidad'] * f['unitario']:.4f}) "
                          f"no coincide con el total de la factura ({f['total']:.2f}).")
        e = p["exp"].upper()
        filas.append(dict(B=mat, C=f["descripcion"], D=n, E=f["cantidad"], F=f["unitario"], G=f["total"],
                          J=1, L=mat, M=f["cantidad"],
                          N=f"{p['d']}//{f['factura']}//{f['fecha']}",
                          O=p["exp"] if e.startswith("EX") else None,
                          P=p["exp"] if e.startswith("CE") else None))
    for mat, f in por_mat.items():
        if mat not in usados:
            avisos.append(f"Material {mat} figura en la factura {f['factura']} pero no está en el pre armado (no se cargó).")
    filas.sort(key=lambda r: str(r["D"]))

    wb = openpyxl.load_workbook(io.BytesIO(plantilla))
    ws = wb.active
    for i, r in enumerate(filas, 2):
        for k, v in r.items():
            ws[f"{k}{i}"] = v
        ws[f"F{i}"].number_format = "General"
        ws[f"E{i}"].number_format = "#,##0.###"
        ws[f"M{i}"].number_format = "#,##0.###"
    buf = io.BytesIO()
    wb.save(buf)
    cols = {"B": "Articulo", "C": "Descripcion", "D": "NCM", "E": "Cantidad", "F": "Unitario", "G": "Total",
            "J": "Unid,Venta", "L": "Modelo", "M": "PN", "N": "Marca/Modelo/Otro",
            "O": "LPCOVUCE0028TXT", "P": "LPCOVUCE0029TXT"}
    df = pd.DataFrame(filas).rename(columns=cols)[list(cols.values())] if filas else pd.DataFrame()
    return buf.getvalue(), df, avisos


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
st.caption("Completa el LOTE BC US (importación Coca-Cola) desde las facturas, el pre armado y el listado de importación.")

referencia = st.text_input("Referencia (nombre del archivo de salida)", key=f"ref_{k}",
                           placeholder="Ej: W41 BC US").strip()
ref_archivo = re.sub(r'[\\/:*?"<>|]+', "-", referencia)

c1, c2 = st.columns(2)
with c1:
    f_lote = st.file_uploader("LOTE BC US (plantilla vacía, Excel)", type=["xlsx"], key=f"lote_{k}")
with c2:
    f_pdfs = st.file_uploader("Facturas / Invoices (PDF, varios)", type=["pdf", "PDF"],
                              accept_multiple_files=True, key=f"pdfs_{k}")
c3, c4 = st.columns(2)
with c3:
    f_pre = st.file_uploader("Pre armado (Excel)", type=["xlsx"], key=f"pre_{k}")
with c4:
    f_list = st.file_uploader("Listado de importación (Excel)", type=["xlsx", "xlsm"], key=f"list_{k}")

faltan = [n for n, f in [("LOTE BC US", f_lote), ("Pre armado", f_pre), ("Listado de importación", f_list)] if not f]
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
            data, df, av2 = armar_lote(f_lote.getvalue(), pre, ncm, items)
            resumen = (pd.DataFrame(items)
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
