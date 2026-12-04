import unicodedata
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

st.set_page_config(
    page_title="Grupo 8 · Interlog",
    page_icon="🔷",
    layout="wide"
)

TZ = ZoneInfo("America/Argentina/Buenos_Aires")


def saludo():
    h = datetime.now(TZ).hour
    if 5 <= h < 12:
        return "¡Buen día, equipo!"
    if 12 <= h < 20:
        return "¡Buenas tardes, equipo!"
    return "¡Buenas noches, equipo!"


def normalizar(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


# Clientes y su color. El orden define el orden de las secciones.
CLIENTES = {
    "Natura / Avon": "#f4a261",
    "Finning": "#e9d35b",
    "Coca-Cola": "#ef7b7b",
    "General": "#6fd3c0",
}

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&family=DM+Sans:wght@300;400;500&display=swap');

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: linear-gradient(160deg, #0f3d4a 0%, #123d4a 40%, #0d3240 100%) !important; }
.block-container { padding: 3rem 4rem 4rem 4rem; max-width: 1200px; }

.portal-header { text-align: center; padding: 20px 0 30px 0; }
.portal-eyebrow { font-family: 'Outfit', sans-serif; font-size: 0.65rem; font-weight: 500; letter-spacing: 0.3em; text-transform: uppercase; color: #5bbfcf; margin-bottom: 16px; }
.portal-title { font-family: 'Outfit', sans-serif; font-size: 3rem; font-weight: 800; color: #ffffff; letter-spacing: 0.08em; text-transform: uppercase; line-height: 1; }
.portal-title span { color: #5bbfcf; }
.portal-subtitle { font-size: 0.75rem; font-weight: 300; letter-spacing: 0.22em; text-transform: uppercase; color: rgba(255,255,255,0.55); margin-top: 12px; }
.divider { width: 40px; height: 2px; background: linear-gradient(90deg, #5bbfcf, transparent); margin: 20px auto 0 auto; }

.hello { text-align: center; margin: 0 0 34px 0; }
.hello-title { font-family: 'Outfit', sans-serif; font-size: 1.5rem; font-weight: 600; color: #ffffff; }
.hello-sub { font-size: 0.9rem; font-weight: 300; color: rgba(255,255,255,0.65); margin-top: 6px; }

.group-label { display: flex; align-items: center; gap: 10px; font-family: 'Outfit', sans-serif; font-size: 0.72rem; font-weight: 600; letter-spacing: 0.22em; text-transform: uppercase; color: rgba(255,255,255,0.8); margin: 34px 0 18px 0; }
.group-dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
.group-count { color: rgba(255,255,255,0.45); font-weight: 500; }
.results-info { font-size: 0.8rem; color: rgba(255,255,255,0.6); padding-top: 0.6rem; }
.no-results { text-align: center; padding: 40px 20px; border: 1px dashed rgba(91,191,207,0.35); border-radius: 14px; color: rgba(255,255,255,0.65); font-size: 0.9rem; margin-top: 24px; }

.card-wrapper { background: rgba(255,255,255,0.07); border: 1px solid rgba(91,191,207,0.25); border-radius: 20px; padding: 26px 24px; margin-bottom: 4px; position: relative; transition: all 0.3s ease; box-shadow: 0 4px 24px rgba(0,0,0,0.2); height: 100%; box-sizing: border-box; }
.card-wrapper:hover { background: rgba(91,191,207,0.12); border-color: rgba(91,191,207,0.55); transform: translateY(-2px); box-shadow: 0 12px 36px rgba(0,0,0,0.3); }
.card-tag { display: inline-block; font-family: 'Outfit', sans-serif; font-size: 0.58rem; font-weight: 600; letter-spacing: 0.18em; text-transform: uppercase; color: #5bbfcf; border: 1px solid rgba(91,191,207,0.4); padding: 3px 10px; border-radius: 20px; margin-bottom: 14px; }
.card-icon { font-size: 1.8rem; margin-bottom: 10px; display: block; }
.card-name { font-family: 'Outfit', sans-serif; font-size: 1.05rem; font-weight: 600; color: #ffffff; margin-bottom: 10px; line-height: 1.3; }
.card-desc { font-size: 0.80rem; color: rgba(255,255,255,0.65); font-weight: 300; line-height: 1.65; margin-bottom: 18px; }
.card-review-badge { display: inline-block; font-family: 'Outfit', sans-serif; font-size: 0.58rem; font-weight: 600; letter-spacing: 0.15em; text-transform: uppercase; color: #f0a500; border: 1px solid rgba(240,165,0,0.4); background: rgba(240,165,0,0.08); padding: 3px 10px; border-radius: 20px; margin-left: 6px; vertical-align: middle; }

.portal-footer { text-align: center; margin-top: 48px; font-size: 0.62rem; color: rgba(255,255,255,0.2); letter-spacing: 0.2em; text-transform: uppercase; }
.footer-line { width: 100%; height: 1px; background: linear-gradient(90deg, transparent, rgba(91,191,207,0.25), transparent); margin-bottom: 20px; }

.stButton > button {
    background: transparent !important;
    border: 1px solid rgba(91,191,207,0.45) !important;
    color: #5bbfcf !important;
    border-radius: 10px !important;
    font-family: 'Outfit', sans-serif !important;
    font-size: 0.72rem !important;
    letter-spacing: 0.1em !important;
    text-transform: uppercase !important;
}
.stButton > button:hover {
    background: rgba(91,191,207,0.15) !important;
    border-color: #5bbfcf !important;
}

.stTextInput input {
    background: rgba(255,255,255,0.07) !important;
    border: 1px solid rgba(91,191,207,0.35) !important;
    border-radius: 10px !important;
    color: #ffffff !important;
}
.stTextInput input::placeholder { color: rgba(255,255,255,0.5) !important; }
.stTextInput input:focus { border-color: #5bbfcf !important; }

[data-testid="stPills"] button {
    background: transparent !important;
    border: 1px solid rgba(91,191,207,0.4) !important;
    color: rgba(255,255,255,0.85) !important;
    border-radius: 999px !important;
}
[data-testid="stPills"] button:hover { border-color: #5bbfcf !important; }
[data-testid="stPills"] button[aria-checked="true"],
[data-testid="stPills"] button[kind="pillsActive"],
[data-testid="stBaseButton-pillsActive"] {
    background: #5bbfcf !important;
    border-color: #5bbfcf !important;
    color: #0d3240 !important;
}

[data-testid="stToolbar"] { visibility: hidden !important; }
[data-testid="stDecoration"] { display: none !important; }
a[href*="github.com"] { display: none !important; }

div[data-testid="column"], div[data-testid="stColumn"] { display: flex; flex-direction: column; }
div[data-testid="column"] > div, div[data-testid="stColumn"] > div { flex: 1; display: flex; flex-direction: column; }
div[data-testid="column"] > div > div, div[data-testid="stColumn"] > div > div { flex: 1; display: flex; flex-direction: column; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="portal-header">
    <div class="portal-eyebrow">Interlog Comercio Exterior</div>
    <div class="portal-title">GRUPO <span>8</span></div>
    <div class="portal-subtitle">Ecosistema de Herramientas Operativas</div>
    <div class="divider"></div>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class="hello">
    <div class="hello-title">{saludo()}</div>
    <div class="hello-sub">Manos a la obra. Herramientas del grupo para control aduanero, documentación y normativa.</div>
</div>
""", unsafe_allow_html=True)

projects = [
    {
        "icon": "✅",
        "name": "Corrector Co Natura",
        "tag": "Auditoría",
        "client": "Natura / Avon",
        "desc": "Validación automática del Certificado de Origen para la cuenta Natura. Detecta inconsistencias y genera reporte de correctores.",
        "page": "pages/1_corrector_co_natura.py"
    },
    {
        "icon": "📋",
        "name": "Corrector Descripciones Finning",
        "tag": "Auditoría",
        "client": "Finning",
        "desc": "Control y corrección de descripciones de mercadería para la cuenta Finning. Verifica y normaliza la uniformidad de datos.",
        "page": "pages/2_corrector_descripciones.py"
    },
    {
        "icon": "📊",
        "name": "KPI Finning",
        "tag": "Reportes",
        "client": "Finning",
        "desc": "Dashboard de indicadores clave de desempeño operativo para la cuenta Finning. Visualización de métricas y seguimiento de gestión.",
        "page": "pages/3_kpi_finning.py"
    },
    {
        "icon": "📑",
        "name": "Planillas KPI CM",
        "tag": "Reportes",
        "client": "Finning",
        "desc": "Generación automática de reportes mensuales de Certificados de Mercadería. Produce CM Presentados y CM Aprobados desde la planilla madre.",
        "page": "pages/4_planillas_kpi_cm.py"
    },
    {
        "icon": "🗂️",
        "name": "Template CM",
        "tag": "Clasificación",
        "client": "Finning",
        "desc": "Generación automática de planillas de clasificación de mercadería para Finning. Procesa FACAERO y DI para producir un template por factura.",
        "page": "pages/5_template_cm.py"
    },
    {
        "icon": "📋",
        "name": "Generador ANMAT Natura",
        "tag": "Importaciones",
        "client": "Natura / Avon",
        "desc": "Generación automática del Anexo de Productos ANMAT para operaciones de importación Natura y Avon. Cruza PL, registros ANMAT, NCM y fabricantes.",
        "page": "pages/6_anexo_anmat_natura.py"
    },
    {
        "icon": "📄",
        "name": "DJIM Finning POWER",
        "tag": "Importaciones",
        "client": "Finning",
        "desc": "Generación automática de DJIM (Excel) y DJIM Electrónica (TXT) para importaciones de motores y bloques Finning Power.",
        "page": "pages/7_DJIM_Finning_POWER.py"
    },
    {
        "icon": "🏛️",
        "name": "RIGI — Normativa y Consultas",
        "tag": "Normativa",
        "client": "General",
        "desc": "Consultá normativa, decretos y análisis sobre el Régimen de Incentivo para Grandes Inversiones (RIGI) en base a fuentes oficiales verificadas.",
        "page": "pages/8_RIGI_Normativa_Consultas.py"
    },
    {
        "icon": "🍽️",
        "name": "INAL — Normativa y Consultas",
        "tag": "Normativa",
        "client": "General",
        "desc": "Consultá normativa y procedimientos del Instituto Nacional de Alimentos (INAL) para importación de productos alimenticios. Fuentes oficiales verificadas.",
        "page": "pages/9_INAL_Normativa_Consultas.py"
    },
    {
        "icon": "🧴",
        "name": "ANMAT — Cosméticos y Perfumes",
        "tag": "Normativa",
        "client": "General",
        "desc": "Consultá normativa y procedimientos de ANMAT para importación de cosméticos y perfumes. Fuentes oficiales verificadas.",
        "page": "pages/10_ANMAT_Cosmeticos_Perfumes.py"
    },
    {
        "icon": "⛏️",
        "name": "Ley Minera — Normativa y Consultas",
        "tag": "Normativa",
        "client": "General",
        "desc": "Consultá normativa sobre el Régimen de Inversiones Mineras (Ley 24.196), prestadores de servicios, comercio exterior minero y RIGI (Ley 27.742).",
        "page": "pages/11_Ley_Minera_Normativa_Consultas.py"
    },
    {
        "icon": "📦",
        "name": "Construcción de Lote",
        "tag": "Importaciones",
        "client": "General",
        "desc": "Generación automática de lotes CME y SIDOM desde facturas PDF. Múltiples proveedores, con lógica de marca, NCM y origen según cliente.",
        "page": "pages/12_Construccion_Lote.py"
    },
    {
        "icon": "⚖️",
        "name": "Analizador de Normativa",
        "tag": "Normativa",
        "client": "General",
        "desc": "Consultá, analizá y cruzá cualquier normativa argentina — BCRA, AFIP, DGI, Boletín Oficial y más. Buscá por número o subí el documento.",
        "page": "pages/13_Analizador_Normativo.py",
        "review": True
    },
    {
        "icon": "🌍",
        "name": "UE-Mercosur — Normativa",
        "tag": "Normativa",
        "client": "General",
        "desc": "Consultá normativa, impactos arancelarios y análisis del Acuerdo UE-Mercosur. Incluye cronograma de desgravación arancelaria. Fuentes verificadas.",
        "page": "pages/14_Acuerdo_EU_Mercosur.py"
    },
    {
        "icon": "🔧",
        "name": "Consulta Catálogo CAT",
        "tag": "Importaciones",
        "client": "Finning",
        "desc": "Consulta masiva de descripciones de repuestos en parts.cat.com. Subí tu listado de códigos, generá los scripts por tanda y consolidá los resultados en un Excel.",
        "page": "pages/15_Consulta_Catalogo_CAT.py"
    },
    {
        "icon": "🔍",
        "name": "Consulta Descripciones CAT",
        "tag": "Importaciones",
        "client": "Finning",
        "desc": "Consultá descripciones en español de repuestos Caterpillar. Ingresá códigos manualmente o subí un Excel. Base de datos de 1.7 millones de partes.",
        "page": "pages/16_Consulta_Descripciones_CAT.py"
    },
    {
        "icon": "📜",
        "name": "Template Unificado con CE",
        "tag": "Clasificación",
        "client": "Finning",
        "desc": "Asignación automática de Certificados Mineros al Template Unificado. Cruza PDFs de CE y RE para identificar el número de CE de cada Item.",
        "page": "pages/17_template_unificado_ce.py"
    },
    {
        "icon": "🚜",
        "name": "Corrector DI FASA/FSM",
        "tag": "Auditoría",
        "client": "Finning",
        "desc": "Validación automática de despachos de importación para Finning Soluciones Mineras. Cruza DI, facturas CAT, CMs, BL, Forwarding, DJ Origen y Excel NCM.",
        "page": "pages/18_corrector_DI_fasa_fsm.py"
    },
    {
        "icon": "🌳",
        "name": "Corrector SENASA",
        "tag": "Auditoría",
        "client": "General",
        "desc": "Cruza la Declaración Jurada de SENASA (embalajes de madera) contra la DI. Valida punto de ingreso, transporte, destino y país de origen/procedencia.",
        "page": "pages/19_corrector_senasa.py"
    },
    {
        "icon": "🥤",
        "name": "Lote Expo Coca",
        "tag": "Exportaciones",
        "client": "Coca-Cola",
        "desc": "Armado automático del LOTE de exportación Coca-Cola. Cruza Orígenes, Picking List, Factura, Exportaciones y DJO para completar NCM, valores, países y normas.",
        "page": "pages/20_Lote_Expo_Coca.py"
    },
    {
        "icon": "🧾",
        "name": "Corrector INAL Coca",
        "tag": "Auditoría",
        "client": "Coca-Cola",
        "desc": "Control del PD de INAL (345, Autorización y Aviso) contra factura, BL/CRT, COA y packing list. Genera un Excel con el resultado.",
        "page": "pages/21_Corrector_INAL_Coca.py"
    },
    {
        "icon": "📦",
        "name": "Lote Consolidado",
        "tag": "Importaciones",
        "client": "Coca-Cola",
        "desc": "Armado automático del LOTE BC US de importación Coca-Cola. Cruza facturas PDF, pre armado y listado de importación para completar artículos, NCM, valores y exp. INAL.",
        "page": "pages/22_Lote_Consolidado.py"
    },
    {
        "icon": "📑",
        "name": "Corrector Docs Coca",
        "tag": "Auditoría",
        "client": "Coca-Cola",
        "desc": "Control de los documentos de importación de Coca-Cola: transporte (BL, CRT o guía aérea), factura, packing list, COA y certificado de origen (NALADISA o Mercosur). Genera un Excel con ✔/✘ y el motivo.",
        "page": "pages/23_Corrector_Docs_Coca.py"
    },
]

TODAS = "Todas"


def limpiar_filtros():
    st.session_state["f_q"] = ""
    st.session_state["f_client"] = TODAS


# ── Buscador y filtros ────────────────────────────────────────────────────────
col_q, col_info, col_clear = st.columns([5, 2, 1])
with col_q:
    q = st.text_input(
        "Buscar herramienta",
        key="f_q",
        placeholder="Buscar por nombre, cliente o tipo…",
        label_visibility="collapsed",
    )

cliente_sel = st.pills(
    "Cliente",
    options=[TODAS] + list(CLIENTES.keys()),
    default=TODAS,
    key="f_client",
    label_visibility="collapsed",
) or TODAS

busqueda = normalizar(q.strip())
visibles = [
    p for p in projects
    if (cliente_sel == TODAS or p["client"] == cliente_sel)
    and (
        not busqueda
        or busqueda in normalizar(" ".join([p["name"], p["desc"], p["tag"], p["client"]]))
    )
]

with col_info:
    st.markdown(
        f'<div class="results-info">Mostrando {len(visibles)} de {len(projects)}</div>',
        unsafe_allow_html=True,
    )
with col_clear:
    if q.strip() or cliente_sel != TODAS:
        st.button("Limpiar", key="btn_limpiar", on_click=limpiar_filtros, use_container_width=True)

if not visibles:
    st.markdown(
        '<div class="no-results">No hay herramientas que coincidan con la búsqueda.</div>',
        unsafe_allow_html=True,
    )

# ── Herramientas agrupadas por cliente ───────────────────────────────────────
for cliente, color in CLIENTES.items():
    items = [p for p in visibles if p["client"] == cliente]
    if not items:
        continue

    st.markdown(
        f'<div class="group-label"><span class="group-dot" style="background:{color}"></span>'
        f'{cliente} <span class="group-count">· {len(items)}</span></div>',
        unsafe_allow_html=True,
    )

    for row_start in range(0, len(items), 3):
        row_items = items[row_start:row_start + 3]
        cols = st.columns(3)
        for i, item in enumerate(row_items):
            with cols[i]:
                review_badge = '<span class="card-review-badge">🔧 En revisión</span>' if item.get("review") else ""
                st.markdown(f"""
                <div class="card-wrapper" style="border-top: 3px solid {color};">
                    <div class="card-tag">{item['tag']}</div>{review_badge}
                    <span class="card-icon">{item['icon']}</span>
                    <div class="card-name">{item['name']}</div>
                    <div class="card-desc">{item['desc']}</div>
                </div>
                """, unsafe_allow_html=True)
                if st.button("Abrir herramienta", key=f"btn_{item['page']}", use_container_width=True):
                    st.switch_page(item["page"])

st.markdown(f"""
<div class="portal-footer">
    <div class="footer-line"></div>
    Grupo 8 · Interlog Comercio Exterior · {datetime.now(TZ).year}
</div>
""", unsafe_allow_html=True)
