import re

import streamlit as st

import co_ue



@st.cache_data(show_spinner=False)
def arancel_base(anio):
    return co_ue.cargar_arancel(co_ue.ARANCEL_DEFAULT, anio)


def fmt(x):
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


st.title("🌍 Comparador CO Mercosur-UE")
st.caption("Subí uno o varios Excel DI y compará cuánto paga cada operación.")

referencia = st.text_input("Referencia (nombre del Excel)", placeholder="Ej.: Cliente - OC 12345")
c1, c2 = st.columns([1, 3])
anio = c1.selectbox("Año del arancel", list(range(2026, 2042)), index=1)
dis = c2.file_uploader("Excel DI", type=["xlsx"], accept_multiple_files=True)
with st.expander("Usar otro archivo de NCM del acuerdo (opcional)"):
    otro = st.file_uploader("Excel NCM Mercosur-UE", type=["xlsx"])

if dis:
    try:
        arancel = co_ue.cargar_arancel(otro, anio) if otro else arancel_base(anio)
    except Exception as e:
        st.error(f"No pude leer el archivo de aranceles: {e}")
        st.stop()

    ops, vistos = [], set()
    for archivo in dis:
        try:
            op = co_ue.procesar_di(archivo, archivo.name, arancel)
        except Exception as e:
            st.error(f"{archivo.name}: {e}")
            continue
        if op["despacho"] in vistos:
            st.warning(f"{archivo.name}: el despacho {op['despacho']} está repetido, lo salteé.")
            continue
        vistos.add(op["despacho"])
        ops.append(op)

    if ops:
        m1, m2, m3 = st.columns(3)
        m1.metric("Total RG (USD)", fmt(sum(o["rg"] for o in ops)))
        m2.metric("Total con CO (USD)", fmt(sum(o["co"] for o in ops)))
        m3.metric("Ahorro (USD)", fmt(sum(o["ahorro"] for o in ops)))
        st.dataframe(
            [{"Despacho": o["despacho"], "Importador": o["empresa"], "Total RG": fmt(o["rg"]),
              "Total con CO": fmt(o["co"]), "Ahorro": fmt(o["ahorro"])} for o in ops],
            hide_index=True)
        for o in ops:
            if o["avisos"]:
                with st.expander(f"⚠️ {o['despacho']}: {len(o['avisos'])} aviso(s) para revisar"):
                    for a in o["avisos"]:
                        st.write("• " + a)
        nombre = re.sub(r'[\\/:*?"<>|]+', "-", referencia).strip(" .-")
        if not nombre:
            st.info("Completá la referencia para descargar el Excel.")
        st.download_button(
            "📥 Descargar Excel", co_ue.generar_excel(ops, anio),
            file_name=f"{nombre}.xlsx", disabled=not nombre,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")
