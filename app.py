import html
import unicodedata
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

st.set_page_config(
    page_title="Grupo 8 · Interlog",
    page_icon="🔷",
    layout="wide",
    initial_sidebar_state="expanded"
)

TZ = ZoneInfo("America/Argentina/Buenos_Aires")
TODAS = "Todas"
COLUMNAS = 4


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
    "Finning (FASA/FSM)": "#e9d35b",
    "Coca-Cola": "#ef7b7b",
    "General / Transversales": "#6fd3c0",
}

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
        "client": "Finning (FASA/FSM)",
        "desc": "Control y corrección de descripciones de mercadería para la cuenta Finning. Verifica y normaliza la uniformidad de datos.",
        "page": "pages/2_corrector_descripciones.py"
    },
    {
        "icon": "📊",
        "name": "KPI Finning",
        "tag": "Reportes",
        "client": "Finning (FASA/FSM)",
        "desc": "Dashboard de indicadores clave de desempeño operativo para la cuenta Finning. Visualización de métricas y seguimiento de gestión.",
        "page": "pages/3_kpi_finning.py"
    },
    {
        "icon": "📑",
        "name": "Planillas KPI CM",
        "tag": "Reportes",
        "client": "Finning (FASA/FSM)",
        "desc": "Generación automática de reportes mensuales de Certificados de Mercadería. Produce CM Presentados y CM Aprobados desde la planilla madre.",
        "page": "pages/4_planillas_kpi_cm.py"
    },
    {
        "icon": "🗂️",
        "name": "Template CM",
        "tag": "Clasificación",
        "client": "Finning (FASA/FSM)",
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
        "client": "Finning (FASA/FSM)",
        "desc": "Generación automática de DJIM (Excel) y DJIM Electrónica (TXT) para importaciones de motores y bloques Finning Power.",
        "page": "pages/7_DJIM_Finning_POWER.py"
    },
    {
        "icon": "🏛️",
        "name": "RIGI — Normativa y Consultas",
        "tag": "Normativa",
        "client": "General / Transversales",
        "desc": "Consultá normativa, decretos y análisis sobre el Régimen de Incentivo para Grandes Inversiones (RIGI) en base a fuentes oficiales verificadas.",
        "page": "pages/8_RIGI_Normativa_Consultas.py"
    },
    {
        "icon": "🍽️",
        "name": "INAL — Normativa y Consultas",
        "tag": "Normativa",
        "client": "General / Transversales",
        "desc": "Consultá normativa y procedimientos del Instituto Nacional de Alimentos (INAL) para importación de productos alimenticios. Fuentes oficiales verificadas.",
        "page": "pages/9_INAL_Normativa_Consultas.py"
    },
    {
        "icon": "🧴",
        "name": "ANMAT — Cosméticos y Perfumes",
        "tag": "Normativa",
        "client": "General / Transversales",
        "desc": "Consultá normativa y procedimientos de ANMAT para importación de cosméticos y perfumes. Fuentes oficiales verificadas.",
        "page": "pages/10_ANMAT_Cosmeticos_Perfumes.py"
    },
    {
        "icon": "⛏️",
        "name": "Ley Minera — Normativa y Consultas",
        "tag": "Normativa",
        "client": "General / Transversales",
        "desc": "Consultá normativa sobre el Régimen de Inversiones Mineras (Ley 24.196), prestadores de servicios, comercio exterior minero y RIGI (Ley 27.742).",
        "page": "pages/11_Ley_Minera_Normativa_Consultas.py"
    },
    {
        "icon": "📦",
        "name": "Construcción de Lote",
        "tag": "Importaciones",
        "client": "General / Transversales",
        "desc": "Generación automática de lotes CME y SIDOM desde facturas PDF. Múltiples proveedores, con lógica de marca, NCM y origen según cliente.",
        "page": "pages/12_Construccion_Lote.py"
    },
    {
        "icon": "⚖️",
        "name": "Analizador de Normativa",
        "tag": "Normativa",
        "client": "General / Transversales",
        "desc": "Consultá, analizá y cruzá cualquier normativa argentina — BCRA, AFIP, DGI, Boletín Oficial y más. Buscá por número o subí el documento.",
        "page": "pages/13_Analizador_Normativo.py",
        "review": True
    },
    {
        "icon": "🌍",
        "name": "UE-Mercosur — Normativa",
        "tag": "Normativa",
        "client": "General / Transversales",
        "desc": "Consultá normativa, impactos arancelarios y análisis del Acuerdo UE-Mercosur. Incluye cronograma de desgravación arancelaria. Fuentes verificadas.",
        "page": "pages/14_Acuerdo_EU_Mercosur.py"
    },
    {
        "icon": "🔧",
        "name": "Consulta Catálogo CAT",
        "tag": "Importaciones",
        "client": "Finning (FASA/FSM)",
        "desc": "Consulta masiva de descripciones de repuestos en parts.cat.com. Subí tu listado de códigos, generá los scripts por tanda y consolidá los resultados en un Excel.",
        "page": "pages/15_Consulta_Catalogo_CAT.py"
    },
    {
        "icon": "🔍",
        "name": "Consulta Descripciones CAT",
        "tag": "Importaciones",
        "client": "Finning (FASA/FSM)",
        "desc": "Consultá descripciones en español de repuestos Caterpillar. Ingresá códigos manualmente o subí un Excel. Base de datos de 1.7 millones de partes.",
        "page": "pages/16_Consulta_Descripciones_CAT.py"
    },
    {
        "icon": "📜",
        "name": "Template Unificado con CE",
        "tag": "Clasificación",
        "client": "Finning (FASA/FSM)",
        "desc": "Asignación automática de Certificados Mineros al Template Unificado. Cruza PDFs de CE y RE para identificar el número de CE de cada Item.",
        "page": "pages/17_template_unificado_ce.py"
    },
    {
        "icon": "🚜",
        "name": "Corrector DI FASA/FSM",
        "tag": "Auditoría",
        "client": "Finning (FASA/FSM)",
        "desc": "Validación automática de despachos de importación para Finning Soluciones Mineras. Cruza DI, facturas CAT, CMs, BL, Forwarding, DJ Origen y Excel NCM.",
        "page": "pages/18_corrector_DI_fasa_fsm.py"
    },
    {
        "icon": "🌳",
        "name": "Corrector SENASA",
        "tag": "Auditoría",
        "client": "General / Transversales",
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
    {
        "icon": "📋",
        "name": "Auditoría Coca",
        "tag": "Auditoría",
        "client": "Coca-Cola",
        "desc": "Armado de la Auditoría Coca-Cola (IMPO y EXPO) desde los Excel del Sidom. Alerta las facturas truncadas y marca los casos para revisar.",
        "page": "pages/24_Auditoria_Coca.py"
    },
    {
        "icon": "🌍",
        "name": "Comparador CO Mercosur-UE",
        "tag": "Importaciones",
        "client": "General / Transversales",
        "desc": "Compara por operación cuánto se paga a Régimen General y con CO del acuerdo Mercosur-UE. Subí los Excel DI y descargá el resumen con el ahorro.",
        "page": "pages/25_Comparador_CO_UE.py"
    },
]


def limpiar_filtros():
    st.session_state["f_q"] = ""
    st.session_state["f_client"] = TODAS


def elegir_cliente(nombre):
    st.session_state["f_client"] = nombre


# Estado inicial de los filtros
st.session_state.setdefault("f_q", "")
st.session_state.setdefault("f_client", TODAS)
cliente_sel = st.session_state.get("f_client") or TODAS

# ── CSS dinámico de la barra lateral (colores y contadores por cliente) ──────
opciones_lateral = [TODAS] + list(CLIENTES.keys())
colores = {TODAS: "#3fc7d9", **CLIENTES}
css_lateral = ""
for idx, nombre in enumerate(opciones_lateral):
    cantidad = len(projects) if nombre == TODAS else len([p for p in projects if p["client"] == nombre])
    css_lateral += (
        f'.st-key-cl_{idx} button p {{ --dot: {colores[nombre]}; --count: "{cantidad}"; }}\n'
    )

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"], .stApp { font-family: 'Inter', system-ui, sans-serif; }
.stApp { background: #0b2229 !important; color: #e8f1f3; }
.block-container { padding: 2.2rem 2.5rem 3rem 2.5rem; max-width: 1500px; }

[data-testid="stHeader"] { background: transparent !important; }
[data-testid="stToolbar"] { visibility: hidden !important; }
[data-testid="stExpandSidebarButton"] { visibility: visible !important; }
[data-testid="stExpandSidebarButton"] * { visibility: visible !important; }
[data-testid="stExpandSidebarButton"] svg, [data-testid="stExpandSidebarButton"] span { color: #3fc7d9 !important; }
[data-testid="stSidebarCollapseButton"] { display: none !important; }
[data-testid="stDecoration"] { display: none !important; }
a[href*="github.com"] { display: none !important; }

/* Barra lateral */
section[data-testid="stSidebar"] { background: #0e2a32 !important; border-right: 1px solid #1d4651; width: 260px !important; min-width: 260px !important; }
[data-testid="stSidebarNav"] { display: none !important; }
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding-top: 1.2rem; }
.brand { padding: 0 10px 18px 10px; }
.brand-title { font-size: 22px; font-weight: 700; letter-spacing: .02em; color: #e8f1f3; }
.brand-title span { color: #3fc7d9; }
.brand-sub { font-size: 11px; letter-spacing: .12em; color: #8fb0b8; margin-top: 4px; }
.side-label { font-size: 11px; letter-spacing: .1em; color: #8fb0b8; padding: 4px 10px 12px 10px; }
.side-foot { font-size: 12px; color: #8fb0b8; padding: 14px 10px; margin-top: 18px; border-top: 1px solid #1d4651; }

section[data-testid="stSidebar"] [data-testid="stButton"] button {
    width: 100%; justify-content: flex-start; background: transparent !important;
    border: 0 !important; border-radius: 8px !important; padding: 9px 10px !important;
    color: #cfe3e8 !important; box-shadow: none !important; min-height: 0;
}
section[data-testid="stSidebar"] [data-testid="stButton"] button:hover { background: #15343d !important; }
section[data-testid="stSidebar"] [data-testid="stButton"] button[data-testid="stBaseButton-primary"] { background: #1a4551 !important; color: #ffffff !important; }
section[data-testid="stSidebar"] [data-testid="stButton"] button [data-testid="stMarkdownContainer"] { width: 100%; }
section[data-testid="stSidebar"] [data-testid="stButton"] button p {
    display: flex; align-items: center; gap: 10px; width: 100%; margin: 0;
    font-size: 14px; font-weight: 500; text-align: left;
}
section[data-testid="stSidebar"] [data-testid="stButton"] button p::before {
    content: ""; flex: none; width: 9px; height: 9px; border-radius: 50%; background: var(--dot, #3fc7d9);
}
section[data-testid="stSidebar"] [data-testid="stButton"] button p::after {
    content: var(--count, ""); margin-left: auto; font-size: 12px; color: #9ab8bf; font-weight: 400;
}
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.2rem; }
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding-top: 0 !important; }

/* Encabezado */
.hello-title { font-size: 30px; font-weight: 700; color: #ffffff; margin: 0; line-height: 1.2; }
.hello-sub { font-size: 14px; line-height: 1.5; color: #9ab8bf; margin: 6px 0 22px 0; max-width: 720px; }
.results-info { font-size: 13px; color: #9ab8bf; padding-top: 0.7rem; white-space: nowrap; }
.no-results { text-align: center; padding: 48px 24px; border: 1px dashed #28586a; border-radius: 12px; color: #9ab8bf; font-size: 14px; margin-top: 24px; }

/* Buscador */
[data-testid="stTextInputRootElement"],
[data-testid="stTextInputRootElement"] > div,
[data-baseweb="input"],
[data-baseweb="base-input"] {
    background: #112f38 !important;
    border-color: #28586a !important;
    border-radius: 10px !important;
}
[data-testid="stTextInputRootElement"]:focus-within { border-color: #3fc7d9 !important; }
.stTextInput input { background: transparent !important; color: #ffffff !important; -webkit-text-fill-color: #ffffff !important; font-size: 14px; }
.stTextInput input::placeholder { color: #8fb0b8 !important; -webkit-text-fill-color: #8fb0b8 !important; }

/* Filtros tipo chip */
button[data-testid="stBaseButton-pills"] {
    background: transparent !important; border: 1px solid #28586a !important;
    color: #cfe3e8 !important; border-radius: 999px !important;
}
button[data-testid="stBaseButton-pills"]:hover { border-color: #3fc7d9 !important; color: #ffffff !important; }
button[data-testid="stBaseButton-pillsActive"] {
    background: #3fc7d9 !important; border: 1px solid #3fc7d9 !important;
    color: #0b2229 !important; border-radius: 999px !important;
}

/* Botón Limpiar */
.st-key-btn_limpiar button {
    background: transparent !important; border: 1px solid #28586a !important;
    color: #3fc7d9 !important; border-radius: 10px !important; font-weight: 600;
}

/* Secciones */
.group-label { display: flex; align-items: center; gap: 10px; font-size: 13px; letter-spacing: .1em; font-weight: 600; text-transform: uppercase; color: #cfe3e8; margin: 30px 0 14px 0; }
.group-dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
.group-count { color: #8fb0b8; font-weight: 500; }

/* Tarjetas: toda la tarjeta es clickeable (botón transparente encima) */
[class*="st-key-card_"] { position: relative; height: var(--g8h); min-height: var(--g8h); flex: none; box-sizing: border-box; }
:root { --g8h: 205px; }
@media (max-width: 1649px) { :root { --g8h: 220px; } }
@media (max-width: 1499px) { :root { --g8h: 240px; } }
@media (max-width: 1399px) { :root { --g8h: 262px; } }
@media (max-width: 1249px) { :root { --g8h: 298px; } }
@media (max-width: 1099px) { :root { --g8h: 380px; } }
[class*="st-key-card_"] > [data-testid="stElementContainer"]:last-child { position: absolute; inset: 0; z-index: 2; height: 100% !important; width: 100%; }
[class*="st-key-card_"] [data-testid="stButton"] { height: 100%; width: 100%; }
[class*="st-key-card_"] [data-testid="stButton"] button { width: 100%; height: 100%; opacity: 0; cursor: pointer; }
.g8card {
    display: flex; flex-direction: column; gap: 8px; box-sizing: border-box;
    padding: 16px; height: var(--g8h); border-radius: 12px;
    background: #112f38; border: 1px solid #1f4a56; transition: border-color .15s, transform .15s;
}
[class*="st-key-card_"]:hover .g8card { border-color: #3fc7d9 !important; transform: translateY(-2px); }
[class*="st-key-card_"]:focus-within .g8card { outline: 2px solid #3fc7d9; outline-offset: 2px; }
.g8top { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.g8tag { font-size: 11px; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; }
.g8rev { font-size: 11px; font-weight: 600; color: #f4c95d; border: 1px solid #f4c95d; border-radius: 999px; padding: 2px 8px; white-space: nowrap; }
.g8name { font-size: 15px; font-weight: 600; color: #ffffff; line-height: 1.3; }
.g8desc { font-size: 12.5px; line-height: 1.45; color: #9ab8bf; }
.g8go { margin-top: auto; padding-top: 6px; font-size: 12px; font-weight: 600; color: #3fc7d9; transition: letter-spacing .15s; }
[class*="st-key-card_"]:hover .g8go { letter-spacing: .02em; }
</style>
""", unsafe_allow_html=True)

st.markdown(f"<style>{css_lateral}</style>", unsafe_allow_html=True)

# ── Barra lateral ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div class="brand">
        <div class="brand-title">GRUPO <span>8</span></div>
        <div class="brand-sub">COMERCIO EXTERIOR</div>
    </div>
    <div class="side-label">CLIENTES</div>
    """, unsafe_allow_html=True)
    for idx, nombre in enumerate(opciones_lateral):
        st.button(
            nombre,
            key=f"cl_{idx}",
            type="primary" if cliente_sel == nombre else "secondary",
            on_click=elegir_cliente,
            args=(nombre,),
            use_container_width=True,
        )
    st.markdown('<div class="side-foot">Interlog Comercio Exterior</div>', unsafe_allow_html=True)

# ── Encabezado ────────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="hello-title">{saludo()}</div>
<div class="hello-sub">Manos a la obra. Herramientas del grupo para control aduanero, documentación y normativa. Buscá por nombre, cliente o tipo.</div>
""", unsafe_allow_html=True)

# ── Buscador y filtros ────────────────────────────────────────────────────────
col_q, col_info, col_clear = st.columns([6, 2, 1])
with col_q:
    q = st.text_input(
        "Buscar herramienta",
        key="f_q",
        placeholder="Buscar herramienta, cliente o tipo…",
        label_visibility="collapsed",
    )

cliente_sel = st.pills(
    "Cliente",
    options=[TODAS] + list(CLIENTES.keys()),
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
        f'{html.escape(cliente)} <span class="group-count">· {len(items)}</span></div>',
        unsafe_allow_html=True,
    )

    for row_start in range(0, len(items), COLUMNAS):
        row_items = items[row_start:row_start + COLUMNAS]
        cols = st.columns(COLUMNAS)
        for i, item in enumerate(row_items):
            with cols[i]:
                with st.container(key=f"card_{item['page']}"):
                    review = '<span class="g8rev">En revisión</span>' if item.get("review") else ""
                    st.markdown(f"""
                    <div class="g8card" style="border-top: 3px solid {color};">
                        <div class="g8top"><span class="g8tag" style="color:{color}">{html.escape(item['tag'])}</span>{review}</div>
                        <div class="g8name">{html.escape(item['name'])}</div>
                        <div class="g8desc">{html.escape(item['desc'])}</div>
                        <div class="g8go">Acceder a la herramienta →</div>
                    </div>
                    """, unsafe_allow_html=True)
                    if st.button(f"Abrir {item['name']}", key=f"btn_{item['page']}", use_container_width=True):
                        st.switch_page(item["page"])
