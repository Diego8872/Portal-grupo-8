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

        imp, fijos = {}, 0.0
        for l in otros:
            pct, base = _num(l["PORCENTAJE"]) / 100, _num(l["BASE IMPONIBLE"])
            cod = str(l["CONCEPTO"]).split(" - ")[0].strip()
            if pct:
                imp[cod] = (str(l["CONCEPTO"]), imp.get(cod, ("", 0.0))[1] + pct)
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
            va_usd=round(va_div(i) * tc, 2), tc=tc, die_rg=die_rg, die_acuerdo=die_co if ue else arancel.get(ncm, (0, die_rg))[1],
            ue="SI" if ue else "NO", te=importe_te, imp=imp, fijos=fijos,
            total_rg=sum(_num(l["IMPORTE"]) for l in conceptos)))

    for f in filas:
        die = f["die_acuerdo"] if f["ue"] == "SI" else f["die_rg"]
        der = round(f["va_usd"] * die, 2)
        base_iva = f["va_usd"] + der + f["te"]
        f["total_co"] = der + f["te"] + sum(round(base_iva * p, 2) for _, p in f["imp"].values()) + f["fijos"]

    # 'Liquidación total': Ingresos Brutos viene abierto por jurisdicción (429 y 450 a 472)
    codigos = {c for f in filas for c in f["imp"]}
    liq_rg = []
    for t in total:
        cod = str(t["CONCEPTO"]).split(" - ")[0].strip()
        if cod in ("010", "011") or cod in codigos:
            grupo = cod
        elif "900" in codigos and (cod == "429" or (cod.isdigit() and 450 <= int(cod) <= 472)):
            grupo = "900"
        else:
            grupo = "OTROS"
        liq_rg.append((str(t["CONCEPTO"]), _num(t["DOLARES"]), grupo))

    rg = sum(v for _, v, _ in liq_rg)
    otros_op = round(sum(v for _, v, g in liq_rg if g == "OTROS"), 2)
    if otros_op:
        avisos.append(f"'Liquidación total' tiene USD {otros_op:,.2f} en conceptos a nivel despacho. "
                      "Se sumaron igual en RG y CO.")
    co = sum(f["total_co"] for f in filas) + otros_op
    return dict(despacho=despacho, interno=caratula.get("INTERNO"), empresa=caratula.get("EMPRESA"),
                referencia=caratula.get("REFERENCIA"), tc=tc, filas=filas, otros=otros_op, liq_rg=liq_rg,
                rg=round(rg, 2), co=round(co, 2), ahorro=round(rg - co, 2),
                avisos=list(dict.fromkeys(avisos)))


def generar_excel(ops, anio):
    wb = openpyxl.Workbook()
    normal, negrita = Font(name="Arial"), Font(name="Arial", bold=True)
    azul, chica = Font(name="Arial", color="0000FF"), Font(name="Arial", italic=True, size=9)
    blanca = Font(name="Arial", bold=True, color="FFFFFF")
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

    def encabezado(ws, fila, titulos):
        for c, t in enumerate(titulos, 1):
            x = celda(ws, fila, c, t, font=blanca)
            x.fill = fondo
            x.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")

    def anchos(ws, lista):
        for c, a in enumerate(lista, 1):
            ws.column_dimensions[get_column_letter(c)].width = a

    res = wb.active
    res.title = "Resumen"
    det = wb.create_sheet("Detalle")
    ara = wb.create_sheet(f"Arancel {anio}")
    liq = wb.create_sheet("Liquidacion RG")
    av = wb.create_sheet("Avisos") if any(o["avisos"] for o in ops) else None
    filas = [f for o in ops for f in o["filas"]]

    # Arancel usado
    encabezado(ara, 1, ["NCM", "DIE RG", f"DIE Mercosur-UE {anio}"])
    aranceles = {}
    for f in filas:
        aranceles.setdefault((f["ncm"], f["die_rg"], f["die_acuerdo"]), len(aranceles) + 2)
    for (ncm, rg_, ue_), r in aranceles.items():
        celda(ara, r, 1, ncm, font=azul)
        celda(ara, r, 2, rg_, PCT, azul)
        celda(ara, r, 3, ue_, PCT, azul)
    anchos(ara, [20, 14, 24])

    # Liquidación del despacho
    encabezado(liq, 1, ["Despacho", "Concepto", "Dólares", "Grupo"])
    r = 1
    for o in ops:
        for concepto, valor, grupo in o["liq_rg"]:
            r += 1
            celda(liq, r, 1, o["despacho"], font=azul)
            celda(liq, r, 2, concepto, font=azul)
            celda(liq, r, 3, valor, NUM, azul)
            celda(liq, r, 4, grupo, font=azul)
    ult_liq = r
    anchos(liq, [20, 36, 16, 10])

    # Detalle
    conceptos = {}
    for f in filas:
        for cod, (nombre, _) in f["imp"].items():
            conceptos.setdefault(cod, nombre)
    cortos = {"415": "IVA", "900": "IIBB"}
    nombre_de = {c: cortos.get(c, n.split(" - ", 1)[-1]) for c, n in conceptos.items()}
    ajustes = any(f["aj_inc"] or f["aj_ded"] for f in filas)
    fijos = any(f["fijos"] for f in filas)

    cols = ["Despacho", "Ítem", "NCM", "Origen", "FOB (div)", "Flete (div)", "Seguro (div)"]
    if ajustes:
        cols += ["Aj. incluir", "Aj. deducir"]
    cols += ["Valor en aduana (div)", "Tipo de cambio", "Valor en aduana (USD)", "DIE RG %", f"DIE UE {anio} %",
             "Aplica CO (SI/NO)", "DIE aplicado %", "Derechos con CO", "Tasa estadística", "Base IVA"]
    for c in conceptos:
        cols += [f"{nombre_de[c]} %", nombre_de[c]]
    if fijos:
        cols += ["Importes fijos"]
    cols += ["TOTAL CON CO", "TOTAL RG (ítem)", "Ahorro"]
    L = {t: get_column_letter(i) for i, t in enumerate(cols, 1)}
    encabezado(det, 1, cols)
    anchos(det, [18, 7, 19, 30] + [14] * (len(cols) - 4))
    det.row_dimensions[1].height = 32
    det.freeze_panes = "E2"

    for r, f in enumerate(filas, 2):
        def pone(titulo, v, fmt=NUM, font=normal, r=r):
            return celda(det, r, cols.index(titulo) + 1, v, fmt, font)

        def ref(titulo, r=r):
            return f"{L[titulo]}{r}"

        fila_ar = aranceles[(f["ncm"], f["die_rg"], f["die_acuerdo"])]
        pone("Despacho", f["despacho"], None, azul)
        pone("Ítem", f["item"], None, azul)
        pone("NCM", f["ncm"], None, azul)
        pone("Origen", f["origen"], None, azul)
        pone("FOB (div)", f["fob"], font=azul)
        pone("Flete (div)", f["flete"], font=azul)
        pone("Seguro (div)", f["seguro"], font=azul)
        va = f"={ref('FOB (div)')}+{ref('Flete (div)')}+{ref('Seguro (div)')}"
        if ajustes:
            pone("Aj. incluir", f["aj_inc"], font=azul)
            pone("Aj. deducir", f["aj_ded"], font=azul)
            va += f"+{ref('Aj. incluir')}-{ref('Aj. deducir')}"
        pone("Valor en aduana (div)", va)
        pone("Tipo de cambio", f["tc"], "0.000000", azul)
        pone("Valor en aduana (USD)", f"=ROUND({ref('Valor en aduana (div)')}*{ref('Tipo de cambio')},2)")
        pone("DIE RG %", f"='{ara.title}'!B{fila_ar}", PCT)
        pone(f"DIE UE {anio} %", f"='{ara.title}'!C{fila_ar}", PCT)
        pone("Aplica CO (SI/NO)", f["ue"], None, azul).fill = amarillo
        pone("DIE aplicado %",
             f'=IF({ref("Aplica CO (SI/NO)")}="SI",MIN({ref("DIE RG %")},{ref(f"DIE UE {anio} %")}),{ref("DIE RG %")})', PCT)
        pone("Derechos con CO", f"=ROUND({ref('Valor en aduana (USD)')}*{ref('DIE aplicado %')},2)")
        pone("Tasa estadística", f["te"], font=azul)
        pone("Base IVA", f"={ref('Valor en aduana (USD)')}+{ref('Derechos con CO')}+{ref('Tasa estadística')}")
        total = [ref("Derechos con CO"), ref("Tasa estadística")]
        for c in conceptos:
            n = nombre_de[c]
            pone(f"{n} %", f["imp"].get(c, ("", 0.0))[1], "0.0000%", azul)
            pone(n, f"=ROUND({ref('Base IVA')}*{ref(n + ' %')},2)")
            total.append(ref(n))
        if fijos:
            pone("Importes fijos", f["fijos"], font=azul)
            total.append(ref("Importes fijos"))
        pone("TOTAL CON CO", "=" + "+".join(total))
        pone("TOTAL RG (ítem)", f["total_rg"], font=azul)
        pone("Ahorro", f"={ref('TOTAL RG (ítem)')}-{ref('TOTAL CON CO')}")
    ult = len(filas) + 1
    det.auto_filter.ref = f"A1:{L['Ahorro']}{ult}"
    celda(det, ult + 1, 1, "TOTAL", font=negrita)
    for t in cols[4:]:
        if not t.endswith("%") and t not in ("Aplica CO (SI/NO)", "Tipo de cambio"):
            celda(det, ult + 1, cols.index(t) + 1, f"=SUM({L[t]}2:{L[t]}{ult})", NUM, negrita)

    # Resumen: un bloque por operación
    res["A1"] = f"Comparativo Régimen General vs. CO Acuerdo Mercosur - UE (arancel {anio})"
    res["A1"].font = Font(name="Arial", bold=True, size=14)
    anchos(res, [34, 22, 20, 18])
    r, totales = 3, []
    for o in ops:
        for etiqueta, valor in [("Despacho", o["despacho"]), ("Interno", o["interno"]),
                                ("Importador", o["empresa"]), ("Referencia", o["referencia"])]:
            celda(res, r, 1, etiqueta, font=negrita)
            res.merge_cells(start_row=r, start_column=2, end_row=r, end_column=4)
            celda(res, r, 2, valor).alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            if etiqueta == "Referencia":
                res.row_dimensions[r].height = 15 * (len(str(valor or "")) // 65 + 1)
            r += 1
        fila_desp = r - 4
        celda(res, r, 1, "Tipo de cambio a USD", font=negrita)
        celda(res, r, 2, o["tc"], "0.000000", azul)
        r += 2
        encabezado(res, r, ["Concepto (USD)", "Régimen General", "Con CO", "Ahorro"])
        r += 1
        inicio = r

        def rg(grupo, d=fila_desp):
            return (f"=SUMIFS('Liquidacion RG'!$C$2:$C${ult_liq},'Liquidacion RG'!$A$2:$A${ult_liq},$B${d},"
                    f"'Liquidacion RG'!$D$2:$D${ult_liq},\"{grupo}\")")

        def co(titulo, d=fila_desp):
            return f"=SUMIF(Detalle!$A$2:$A${ult},$B${d},Detalle!${L[titulo]}$2:${L[titulo]}${ult})"

        lineas = [("Derechos de importación", rg("010"), co("Derechos con CO")),
                  ("Tasa de estadística", rg("011"), co("Tasa estadística"))]
        for c, nombre in conceptos.items():
            etiqueta = {"415": "IVA", "900": "Ingresos Brutos"}.get(c, nombre_de[c])
            lineas.append((etiqueta, rg(c), co(nombre_de[c])))
        if o["otros"] or any(f["fijos"] for f in o["filas"]):
            y = rg("OTROS")
            if fijos:
                z = y[1:] + "+" + co("Importes fijos")[1:]
                lineas.append(("Otros conceptos", "=" + z, "=" + z))
            else:
                lineas.append(("Otros conceptos", y, y))
        for etiqueta, a, b in lineas:
            celda(res, r, 1, etiqueta)
            celda(res, r, 2, a, NUM)
            celda(res, r, 3, b, NUM)
            celda(res, r, 4, f"=B{r}-C{r}", NUM)
            r += 1
        celda(res, r, 1, "TOTAL A PAGAR", font=negrita)
        for c in (2, 3, 4):
            l = get_column_letter(c)
            celda(res, r, c, f"=SUM({l}{inicio}:{l}{r - 1})", NUM, negrita).fill = amarillo
        totales.append(r)
        r += 3

    if len(ops) > 1:
        encabezado(res, r, ["Total de todas las operaciones (USD)", "Régimen General", "Con CO", "Ahorro"])
        celda(res, r + 1, 1, f"{len(ops)} despachos", font=negrita)
        for c in (2, 3, 4):
            l = get_column_letter(c)
            celda(res, r + 1, c, "=" + "+".join(f"{l}{t}" for t in totales), NUM, negrita).fill = amarillo
        r += 3

    res.cell(r - 1, 1, "Beneficio solo para orígenes UE (editable en Detalle, columna 'Aplica CO'). "
                       "NCM excluidas tributan el arancel general.").font = chica

    if av:
        encabezado(av, 1, ["Despacho", "Aviso"])
        anchos(av, [20, 120])
        n = 1
        for o in ops:
            for a in o["avisos"]:
                n += 1
                celda(av, n, 1, o["despacho"])
                celda(av, n, 2, a)

    for ws in wb:
        ws.page_setup.orientation = "landscape"
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToHeight = 0
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
