"""Motor de cálculo y Excel: Régimen General vs CO Mercosur-UE."""
import io, re, unicodedata
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

ARANCEL_DEFAULT = Path(__file__).parent / "data" / "NCM_MERCOSUR_UE.xlsx"

PAISES_UE = ["ALEMANIA", "AUSTRIA", "BELGICA", "BULGARIA", "CHIPRE", "CROACIA", "DINAMARCA",
             "ESLOVAQUIA", "ESLOVACA", "ESLOVENIA", "ESPA.A", "ESTONIA", "FINLANDIA", "FRANCIA",
             "GRECIA", "HUNGRIA", "IRLANDA(?! DEL NORTE)", "ITALIA", "LETONIA", "LITUANIA",
             "LUXEMBURGO", "MALTA", "PAISES BAJOS", "HOLANDA", "POLONIA", "PORTUGAL", "CHECA",
             "CHEQUIA", "RUMANIA", "RUMANIA", "SUECIA"]
RE_UE = re.compile(r"\b(" + "|".join(PAISES_UE) + r")\b")


def _norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    return s.upper().strip()


def es_ue(origen):
    o = _norm(origen)
    if "ESPA" in o and "?" in o:
        return True
    return bool(RE_UE.search(o))


def _num(x):
    return float(x) if x not in (None, "") else 0.0


def _pct(x):
    m = re.match(r"\s*([\d.,]+)\s*%", str(x))
    return float(m.group(1).replace(",", ".")) / 100 if m else None


def cargar_arancel(fuente, anio):
    """Devuelve {ncm: (die_actual, die_anio, categoria)}."""
    wb = openpyxl.load_workbook(fuente, data_only=True, read_only=True)
    out = {}
    for ws in wb.worksheets:
        col_anio = None
        for r in ws.iter_rows(values_only=True):
            if not r or r[0] is None:
                continue
            if str(r[0]).strip() == "Código NCM":
                enc = [str(c).strip() for c in r]
                col_anio = enc.index(str(anio)) if str(anio) in enc else None
                continue
            if not re.match(r"\d{4}\.\d{2}\.\d{2}", str(r[0])):
                continue
            die, cat = _pct(r[2]), str(r[3]).strip()
            if die is None:
                continue
            nuevo = die
            if col_anio is not None and cat != "E":
                nuevo = _pct(r[col_anio])
                if nuevo is None:  # celda vacía: ya pasó el año de desgravación total
                    libre = r[4]
                    nuevo = 0.0 if str(libre).isdigit() and anio >= int(libre) else die
            out[str(r[0]).strip()] = (die, nuevo, cat)
    if not out:
        raise ValueError("No encontré posiciones NCM en el archivo de aranceles.")
    return out


def _registros(wb, hoja):
    if hoja not in wb.sheetnames:
        raise ValueError(f"Falta la solapa '{hoja}'.")
    filas = wb[hoja].iter_rows(values_only=True)
    enc = next(filas)
    return [dict(zip(enc, r)) for r in filas if r and r[0] is not None]


def procesar_di(fuente, nombre, arancel):
    wb = openpyxl.load_workbook(fuente, data_only=True)
    items = _registros(wb, "Item")
    liq = _registros(wb, "Liquidación ítem")
    total = _registros(wb, "Liquidación total")
    caratula = _registros(wb, "Carátula")[0]
    m = re.search(r"\d{5}[A-Z]{2}\d{5,}[A-Z]?", nombre.upper())
    despacho = m.group(0) if m else str(caratula.get("INTERNO") or nombre)
    avisos = []

    por_item = {}
    for l in liq:
        por_item.setdefault(str(l["ITEM"]), []).append(l)

    def va_div(i):
        return (_num(i["VALOR FOB"]) + _num(i["FLETE EN DIV"]) + _num(i["SEGURO EN DIV"])
                + _num(i.get("AJUSTE A INCLUIR")) - _num(i.get("AJUSTE A DEDUCIR")))

    # Tipo de cambio divisa -> USD que surge del propio despacho
    base_usd = base_div = 0.0
    for i in items:
        for l in por_item.get(str(i["ITEM"]), []):
            if str(l["CONCEPTO"]).startswith(("010", "011")):
                base_usd += _num(l["BASE IMPONIBLE"])
                base_div += va_div(i)
                break
    if not base_div:
        raise ValueError("No hay base imponible en 'Liquidación ítem' para obtener el tipo de cambio.")
    tc = round(base_usd / base_div, 6)

    filas = []
    for i in items:
        item, ncm = str(i["ITEM"]), str(i["NCM"]).strip()
        conceptos = por_item.get(item, [])
        der = next((l for l in conceptos if str(l["CONCEPTO"]).startswith("010")), None)
        te = next((l for l in conceptos if str(l["CONCEPTO"]).startswith("011")), None)
        otros = [l for l in conceptos if not str(l["CONCEPTO"]).startswith(("010", "011"))]
        ref = der or te
        va_usd = _num(ref["BASE IMPONIBLE"]) if ref else round(va_div(i) * tc, 2)
        die_rg = _num(der["PORCENTAJE"]) / 100 if der else 0.0
        importe_te = _num(te["IMPORTE"]) if te else 0.0
        der_rg = _num(der["IMPORTE"]) if der else 0.0

        pct_imp, fijos, detalle = 0.0, 0.0, []
        for l in otros:
            pct, base = _num(l["PORCENTAJE"]) / 100, _num(l["BASE IMPONIBLE"])
            if pct:
                pct_imp += pct
                detalle.append(f"{l['CONCEPTO']} {pct:.4%}")
                if abs(base - (va_usd + der_rg + importe_te)) > 1:
                    avisos.append(f"Ítem {item}: la base de '{l['CONCEPTO']}' no es valor en aduana + "
                                  "derechos + tasa estadística. Revisar.")
            else:
                fijos += _num(l["IMPORTE"])
                avisos.append(f"Ítem {item}: '{l['CONCEPTO']}' no tiene porcentaje; se mantiene igual en RG y CO.")

        ue = es_ue(i["ORIGEN"])
        die_co = die_rg
        if ncm not in arancel:
            if ue:
                avisos.append(f"Ítem {item}: NCM {ncm} no está en el archivo del acuerdo; se calculó a RG.")
        else:
            die_actual, die_anio, cat = arancel[ncm]
            if ue:
                die_co = min(die_rg, die_anio)
                if cat == "E":
                    avisos.append(f"Ítem {item}: NCM {ncm} excluida del acuerdo (categoría E).")
                elif abs(die_actual - die_rg) > 1e-6:
                    avisos.append(f"Ítem {item}: el despacho liquida {die_rg:.2%} de derechos y el archivo "
                                  f"del acuerdo indica {die_actual:.2%} actual. Revisar.")
        if i.get("ACUERDO"):
            avisos.append(f"Ítem {item}: ya declara el acuerdo '{i['ACUERDO']}'. Revisar.")

        filas.append(dict(
            despacho=despacho, item=item, ncm=ncm, origen=i["ORIGEN"],
            fob=_num(i["VALOR FOB"]), flete=_num(i["FLETE EN DIV"]), seguro=_num(i["SEGURO EN DIV"]),
            aj_inc=_num(i.get("AJUSTE A INCLUIR")), aj_ded=_num(i.get("AJUSTE A DEDUCIR")),
            va_usd=va_usd, die_rg=die_rg, die_acuerdo=die_co if ue else arancel.get(ncm, (0, die_rg))[1],
            ue="SI" if ue else "NO", te=importe_te, pct_imp=pct_imp, fijos=fijos,
            total_rg=sum(_num(l["IMPORTE"]) for l in conceptos),
            conceptos=" + ".join(detalle)))

    for f in filas:
        die = f["die_acuerdo"] if f["ue"] == "SI" else f["die_rg"]
        der = round(f["va_usd"] * die, 2)
        base_iva = f["va_usd"] + der + f["te"]
        f["total_co"] = der + f["te"] + round(base_iva * f["pct_imp"], 2) + f["fijos"]

    rg = sum(_num(t["DOLARES"]) for t in total)
    suma_items = sum(f["total_rg"] for f in filas)
    otros_op = round(rg - suma_items, 2)
    if abs(otros_op) <= 1:  # diferencia de redondeo
        otros_op = 0.0
    else:
        avisos.append(f"'Liquidación total' difiere de la suma de ítems en USD {otros_op:,.2f} "
                      "(conceptos a nivel despacho). Se sumó igual en RG y CO.")
    co = sum(f["total_co"] for f in filas) + otros_op
    return dict(despacho=despacho, interno=caratula.get("INTERNO"), empresa=caratula.get("EMPRESA"),
                referencia=caratula.get("REFERENCIA"), tc=tc, filas=filas, otros=otros_op,
                rg=round(rg, 2), co=round(co, 2), ahorro=round(rg - co, 2),
                avisos=list(dict.fromkeys(avisos)))


def generar_excel(ops, anio):
    wb = openpyxl.Workbook()
    normal, negrita = Font(name="Arial"), Font(name="Arial", bold=True)
    azul = Font(name="Arial", color="0000FF")
    fondo = PatternFill("solid", fgColor="1F3864")
    amarillo = PatternFill("solid", fgColor="FFF2CC")
    lado = Side(style="thin", color="BFBFBF")
    borde = Border(lado, lado, lado, lado)
    NUM, PCT = "#,##0.00;-#,##0.00;-", "0.00%"

    def celda(ws, f, c, v, fmt=None, font=normal):
        x = ws.cell(f, c, v)
        x.font, x.border = font, borde
        if fmt:
            x.number_format = fmt
        return x

    def encabezado(ws, titulos, anchos):
        for c, (t, a) in enumerate(zip(titulos, anchos), 1):
            x = celda(ws, 1, c, t, font=Font(name="Arial", bold=True, color="FFFFFF"))
            x.fill = fondo
            x.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
            ws.column_dimensions[get_column_letter(c)].width = a
        ws.row_dimensions[1].height = 32
        ws.freeze_panes = "B2"

    res = wb.active
    res.title = "Resumen"
    det = wb.create_sheet("Detalle")
    av = wb.create_sheet("Avisos")

    encabezado(det, ["Despacho", "Ítem", "NCM", "Origen", "FOB (div)", "Flete (div)", "Seguro (div)",
                     "Aj. incluir", "Aj. deducir", "Valor en aduana (div)", "Valor en aduana (USD)",
                     "DIE RG %", f"DIE UE {anio} %", "Aplica CO (SI/NO)", "DIE aplicado %",
                     "Derechos con CO", "Tasa estadística", "Base IVA", "% impuestos", "Impuestos",
                     "Importes fijos", "TOTAL CON CO", "TOTAL RG", "Ahorro", "Impuestos incluidos"],
               [18, 7, 19, 30] + [14] * 20 + [80])
    r = 1
    for op in ops:
        for f in op["filas"]:
            r += 1
            vals = [f["despacho"], f["item"], f["ncm"], f["origen"], f["fob"], f["flete"], f["seguro"],
                    f["aj_inc"], f["aj_ded"]]
            for c, v in enumerate(vals, 1):
                celda(det, r, c, v, NUM if c >= 5 else None, azul)
            celda(det, r, 10, f"=E{r}+F{r}+G{r}+H{r}-I{r}", NUM)
            celda(det, r, 11, f["va_usd"], NUM, azul)
            celda(det, r, 12, f["die_rg"], PCT, azul)
            celda(det, r, 13, f["die_acuerdo"], PCT, azul)
            celda(det, r, 14, f["ue"], font=azul).fill = amarillo
            celda(det, r, 15, f'=IF(N{r}="SI",MIN(L{r},M{r}),L{r})', PCT)
            celda(det, r, 16, f"=ROUND(K{r}*O{r},2)", NUM)
            celda(det, r, 17, f["te"], NUM, azul)
            celda(det, r, 18, f"=K{r}+P{r}+Q{r}", NUM)
            celda(det, r, 19, f["pct_imp"], "0.0000%", azul)
            celda(det, r, 20, f"=ROUND(R{r}*S{r},2)", NUM)
            celda(det, r, 21, f["fijos"], NUM, azul)
            celda(det, r, 22, f"=P{r}+Q{r}+T{r}+U{r}", NUM)
            celda(det, r, 23, f["total_rg"], NUM, azul)
            celda(det, r, 24, f"=W{r}-V{r}", NUM)
            celda(det, r, 25, f["conceptos"])
    ult = r
    det.auto_filter.ref = f"A1:Y{ult}"

    encabezado(res, ["Despacho", "Interno", "Importador", "Referencia", "Tipo de cambio a USD",
                     "Conceptos a nivel despacho (USD)", "Total RG (USD)", "Total con CO (USD)",
                     "Ahorro (USD)"], [20, 12, 32, 45, 14, 18, 18, 18, 16])
    for n, op in enumerate(ops, 2):
        vals = [op["despacho"], op["interno"], op["empresa"], op["referencia"], op["tc"], op["otros"]]
        for c, v in enumerate(vals, 1):
            x = celda(res, n, c, v, "0.000000" if c == 5 else NUM if c == 6 else None)
            x.alignment = Alignment(vertical="top", wrap_text=c == 4)
        celda(res, n, 7, op["rg"], NUM, azul)
        celda(res, n, 8, f"=SUMIF(Detalle!$A$2:$A${ult},A{n},Detalle!$V$2:$V${ult})+F{n}", NUM)
        celda(res, n, 9, f"=G{n}-H{n}", NUM).fill = amarillo
    t = len(ops) + 2
    celda(res, t, 1, "TOTAL", font=negrita)
    for c in (7, 8, 9):
        l = get_column_letter(c)
        celda(res, t, c, f"=SUM({l}2:{l}{t - 1})", NUM, negrita)
    nota = res.cell(t + 2, 1, f"Arancel del acuerdo año {anio}. Beneficio solo para orígenes UE "
                              "(editable en Detalle, columna 'Aplica CO'). RG según 'Liquidación total'.")
    nota.font = Font(name="Arial", italic=True, size=9)

    encabezado(av, ["Despacho", "Aviso"], [20, 120])
    n = 1
    for op in ops:
        for a in op["avisos"]:
            n += 1
            celda(av, n, 1, op["despacho"])
            celda(av, n, 2, a)

    for ws in wb:
        ws.page_setup.orientation = "landscape"
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToHeight = 0
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
