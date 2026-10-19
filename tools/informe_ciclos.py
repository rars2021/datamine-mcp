"""Informe PDF A4 del caso Scooplab -> Datamine: ciclo de acarreo según tesis, Excel, Scooplab y Datamine.

Lee _salidas/ciclos/scooplab_dorado.json y, si existe, el último _salidas/ciclos/proyecto_*/ciclos.dm (F09, Studio RM).
Escribe _salidas/ciclos/informe_ciclo_acarreo.pdf. ReportLab, Helvetica, azul marino.
Uso: python -I tools\\informe_ciclos.py   (Python con reportlab; la .venv no lo trae)
"""
import datetime as dt
import glob
import json
import os
import sys

from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "datamine-mcp", "tests"))
import _dm_formato as F  # noqa: E402

CIC = os.path.join(RAIZ, "_salidas", "ciclos")
NAVY = colors.HexColor("#1F3A5F")
GRIS = colors.HexColor("#6B7280")
TENUE = colors.HexColor("#E5E7EB")
FONDO = colors.HexColor("#F3F5F8")

st = {
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=15, leading=19, textColor=NAVY, spaceAfter=4),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=NAVY, spaceBefore=10, spaceAfter=4),
    "p": ParagraphStyle("p", fontName="Helvetica", fontSize=9, leading=12.5, alignment=TA_LEFT),
    "nota": ParagraphStyle("nota", fontName="Helvetica-Oblique", fontSize=8, leading=10.5, textColor=GRIS),
    "celda": ParagraphStyle("celda", fontName="Helvetica", fontSize=8, leading=10),
}


def tabla(filas, anchos, cabecera=True):
    celdas = [[Paragraph(("<font color='white'><b>%s</b></font>" if cabecera and i == 0 else "%s") % c, st["celda"]) for c in f]
              for i, f in enumerate(filas)]
    t = Table(celdas, colWidths=anchos, repeatRows=1 if cabecera else 0)
    estilo = [("GRID", (0, 0), (-1, -1), 0.25, TENUE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
    if cabecera:
        estilo += [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white)]
    t.setStyle(TableStyle(estilo))
    return t


def grafico(casos, ciclos, tesis, excel, dm):
    """Barras horizontales del ciclo de Scooplab (LH307) por caso, con la tesis y el Excel como líneas de referencia."""
    w, h, izq, der, arr, aba = 16.5 * cm, 5.6 * cm, 3.6 * cm, 1.0 * cm, 0.5 * cm, 0.9 * cm
    d = Drawing(w, h)
    xmax = 3.5
    x = lambda v: izq + (w - izq - der) * v / xmax  # noqa: E731
    paso = (h - arr - aba) / len(casos)
    for k in range(8):
        v = 0.5 * k
        d.add(Line(x(v), aba, x(v), h - arr, strokeColor=TENUE, strokeWidth=0.5))
        d.add(String(x(v), aba - 10, "%.1f" % v, fontName="Helvetica", fontSize=7, fillColor=GRIS, textAnchor="middle"))
    d.add(String(izq + (w - izq - der) / 2, 2, "minutos por ciclo", fontName="Helvetica", fontSize=7, fillColor=GRIS, textAnchor="middle"))
    for i, (c, v) in enumerate(zip(casos, ciclos)):
        y = h - arr - (i + 1) * paso + paso * 0.25
        d.add(Rect(x(0), y, x(v) - x(0), paso * 0.5, fillColor=NAVY, strokeColor=None))
        d.add(String(izq - 5, y + paso * 0.18, c, fontName="Helvetica", fontSize=8, textAnchor="end"))
        etiqueta = "%.3f" % v + ("  ·  Datamine %.3f" % dm[i] if dm[i] is not None else "")
        d.add(String(x(v) - 4, y + paso * 0.18, etiqueta, fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.white, textAnchor="end"))
    for v, txt in ((excel, "Excel %.2f" % excel), (tesis, "tesis %.1f" % tesis)):
        d.add(Line(x(v), aba, x(v), h - arr + 2, strokeColor=GRIS, strokeWidth=1, strokeDashArray=[3, 2]))
        d.add(String(x(v), h - arr + 4, txt, fontName="Helvetica", fontSize=7, fillColor=GRIS, textAnchor="middle"))
    return d


def main():
    dor = json.load(open(os.path.join(CIC, "scooplab_dorado.json"), encoding="utf-8"))
    p = dor["parametros"]
    fijo = p["tiempo_de_carga"] + p["tiempo_de_descarga"] + p["demoras_variables"]
    casos = [c["id"] for c in dor["casos"]]
    dm, proyecto = {}, None
    hechos = sorted(glob.glob(os.path.join(CIC, "proyecto_*", "ciclos.dm")))
    if hechos:
        proyecto = hechos[-1]
        r = F.leer(proyecto)
        nom = [c["nombre"] for c in r["campos"]]
        for f in r["filas"]:
            x = dict(zip(nom, f))
            dm[(int(x["CASO"]), int(x["EQUIPO"]))] = x["CICLO"]
    sel = next(n for n, e in dor["equipos"].items() if e["seleccionado"])
    otros = [n for n in dor["equipos"] if n != sel]

    out = os.path.join(CIC, "informe_ciclo_acarreo.pdf")
    doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                            title="Ciclo de acarreo del scoop - Mina Socorro", author="Datamine MCP")
    E = []
    E.append(Paragraph("Ciclo de acarreo del scoop · Mina Socorro (U.P. Uchucchacua)", st["h1"]))
    E.append(Paragraph("Tesis, Excel, Scooplab y Datamine Studio RM · %s" % dt.date.today().strftime("%d-%m-%Y"), st["p"]))
    E.append(Spacer(1, 4))
    E.append(Paragraph("Las rutas de los cuatro casos son trazos de diseño de Scooplab (red.json y casos/*.json), "
                       "<b>no topografía de la mina</b>. Pendientes y secciones, de la tesis; coordenadas, radios y sobreanchos, de diseño.", st["nota"]))

    E.append(Paragraph("1. Resultado", st["h2"]))
    e = dor["equipos"][sel]
    filas = [["Caso", "Ida (m)", "Vuelta (m)", "Desnivel (m)", "Scooplab (min)", "Datamine (min)", "Rend. nominal (TCS/h)"]]
    for i, c in enumerate(casos, 1):
        r = e["casos"][c]
        d = dm.get((i, int(sel)))
        filas.append([c, "%.2f" % r["d_acarreo"], "%.2f" % r["d_retorno"], "%+.2f" % r["desnivel"], "%.3f" % r["ciclo"],
                      "%.3f" % d if d is not None else "pendiente", "%.1f" % r["rend_nominal"]])
    E.append(Paragraph("Equipo seleccionado en Scooplab: <b>%s</b> (n = %s; %.0f kW, %.0f kg + %.0f kg de carga, %.2f TCS por cuchara)." % (
        e["modelo"], sel, e["potencia_kw"], e["peso_kg"], e["carga_util_kg"], e["capacidad_cuchara_tcs"]), st["p"]))
    E.append(Spacer(1, 3))
    E.append(tabla(filas, [3.3 * cm, 1.7 * cm, 1.8 * cm, 2.0 * cm, 2.3 * cm, 2.4 * cm, 3.5 * cm]))
    E.append(Spacer(1, 6))
    E.append(grafico(casos, [e["casos"][c]["ciclo"] for c in casos], dor["tesis"]["ciclo_min"], dor["excel"]["ciclo_min"],
                     [dm.get((i, int(sel))) for i in range(1, len(casos) + 1)]))
    for n in otros:
        o = dor["equipos"][n]
        E.append(Paragraph("Con el <b>%s</b> (n = %s, el scoop de 3.5 yd³ de la tesis; identificación inferida, la tesis no nombra el modelo): %s min." % (
            o["modelo"], n, ", ".join("%s %.3f" % (c, o["casos"][c]["ciclo"]) for c in casos)), st["p"]))
    if not dm:
        E.append(Paragraph("La columna Datamine queda pendiente: el cálculo en Studio RM (F09, macro CICLO con EXTRA, MGSORT, ACCMLT, STATS y JOIN) "
                           "está listo en _salidas/ciclos/dm y en la prueba live_ciclo_scooplab.py, y necesita permiso para abrir Studio RM.", st["nota"]))
    else:
        E.append(Paragraph("Datamine: %s" % proyecto, st["nota"]))

    E.append(Paragraph("2. Las tres cifras y por qué difieren", st["h2"]))
    r = e["casos"]["rampa_fernando"]
    plano = fijo + r["d_acarreo"] / 1000 / p["velocidad_cargado"] * 60 + r["d_retorno"] / 1000 / p["velocidad_vacio"] * 60
    filas = [["Fuente", "Ciclo (min)", "Qué es"],
             ["Tesis (Deudor Yalico 2019)", "%.1f" % dor["tesis"]["ciclo_min"],
              "Ciclo promedio medido por cuchara en el tajo 6675-2, ventanas 1 a 13 al echadero intermedio; no se desglosa ni da distancias "
              "(PDF 72, Tabla 22 en PDF 73). Con 4.17 TCS por cuchara da 83.4 TCS/h nominal; DM 80 % y UE 75 % (PDF 73)."],
             ["Excel v3 (B34)", "%.2f" % dor["excel"]["ciclo_min"],
              "Carga %.1f + 80 m a %g km/h + descarga %.1f + 80 m a %g km/h + demoras %.1f. Distancias, velocidades y tiempos fijos son "
              "supuestos del Excel: la tesis no los trae." % (p["tiempo_de_carga"], p["velocidad_cargado"], p["tiempo_de_descarga"],
                                                             p["velocidad_vacio"], p["demoras_variables"])],
             ["Scooplab (rampa_fernando)", "%.3f" % r["ciclo"],
              "Los mismos tiempos fijos (%.1f min) sobre la ruta de diseño: %.1f m de ida y %.1f m de vuelta, maniobras en reversa incluidas, "
              "y velocidad limitada por potencia en subida." % (fijo, r["d_acarreo"], r["d_retorno"])]]
    E.append(tabla(filas, [3.6 * cm, 1.8 * cm, 11.6 * cm]))
    E.append(Spacer(1, 4))
    E.append(Paragraph(
        "De 2.40 a %.3f min en la Rampa Fernando: <b>+%.3f min por distancia</b> (la ruta de diseño mide %.0f m por sentido contra 80 m; "
        "a velocidad plana el ciclo sería %.3f) y <b>+%.3f min por pendiente</b> (vacío en subida a +13 y +15 %%, v = min(v_plano, 0.49·P/(m·g·(0.03+i)))). "
        "En bajada manda la velocidad plana: no se modela el frenado. La tesis (3.0) queda entre ambos: es una medición, "
        "con demoras reales que el Excel solo aproxima con 0.5 min." % (
            r["ciclo"], plano - dor["excel"]["ciclo_min"], (r["d_acarreo"] + r["d_retorno"]) / 2, plano, r["ciclo"] - plano), st["p"]))
    E.append(Paragraph(
        "El caso ciclo_minado (subnivel plano, %.1f m por sentido) da %.3f, casi el Excel: misma lógica, distancia parecida y sin pendiente. "
        "En la profundización el mineral sube cargado a +13 %%: la ida toma %.3f min para %.0f m (a velocidad plana serían %.3f). "
        "En la ventana negativa la salida cargada en reversa sube el −17 %% de la ventana: ida %.3f min para %.0f m." % (
            e["casos"]["ciclo_minado"]["d_acarreo"], e["casos"]["ciclo_minado"]["ciclo"],
            e["casos"]["subida"]["t_acarreo"], e["casos"]["subida"]["d_acarreo"], e["casos"]["subida"]["d_acarreo"] / 1000 / p["velocidad_cargado"] * 60,
            e["casos"]["ventana_negativa"]["t_acarreo"], e["casos"]["ventana_negativa"]["d_acarreo"]), st["p"]))

    E.append(Paragraph("3. Datos y fuentes", st["h2"]))
    filas = [["Dato", "Valor", "Fuente"],
             ["Capacidad por cuchara", "4.17 TCS", "Tesis PDF 72 (impr. 60), Tabla 21"],
             ["Ciclo / rendimiento", "3 min · 83.4 TCS/h", "Tesis PDF 72; Tabla 22, PDF 73"],
             ["DM / UE", "80 % / 75 %", "Tesis PDF 73 (impr. 61), Tabla 22"],
             ["Rampa Fernando", "4.0 × 4.0 m, −13 %", "Tesis PDF 90 (anexo)"],
             ["Rampas positivas", "3.0 × 3.0 y 2.7 × 2.7 m, +15 %", "Tesis PDF 90-91. Excel y Scooplab usan 3.0 × 3.7 (sin fuente en la tesis)"],
             ["Ventanas", "3.0 × 3.0 m; negativas −17 %", "Tesis PDF 91-92"],
             ["Distancia, velocidades, carga, descarga, demoras", "80 m · 8/12 km/h · 0.6/0.3/0.5 min", "Excel B27-B33: supuestos"],
             ["η = 0.49, rodadura 3 %", "regla de velocidad", "Scooplab engine/red.py, ajustado a la ficha ST3.5"],
             ["Coordenadas, radios, sobreanchos", "—", "Diseño de Scooplab"]]
    E.append(tabla(filas, [5.0 * cm, 4.6 * cm, 7.4 * cm]))
    E.append(Paragraph("Tabla completa: docs/caso_scooplab/F0_DATOS.md.", st["nota"]))

    E.append(Paragraph("4. Qué se hizo en Datamine", st["h2"]))
    for txt in (
        "<b>F1 (hecho, sin Studio RM).</b> tools/scooplab_a_dm.py escribe con DmFile, por caso: ejes por tramo (XP YP ZP PTN PVALUE, TRAMO, "
        "SECCION, PEND, ANCHO, ALTO), curvas muestreadas cada 0.5 m con su radio, nodos (frente, cámara, echadero), segmentos de la ruta "
        "(fase, marcha, longitud, pendiente, masa, potencia) y la ruta como strings. test_scooplab_red.py: 26/26; las tablas releídas con DmFile "
        "y con el lector propio coinciden celda a celda, y las longitudes y desniveles por ruta son los de Scooplab (diferencia 0.0000 m).",
        "<b>F2 (pendiente).</b> Sólidos de las labores: extrude-strings y link-* piden diálogo o clics; se buscará su ingreso automático "
        "(respuestas entre comillas, @point=, Clave=Valor;) antes de declararlos bloqueados.",
        ("<b>F3 (hecha, Studio RM en vivo por COM).</b> " if dm else "<b>F3 (lista, sin correr).</b> ") +
        "Macro CICLO: EXTRA calcula V y T por segmento con la regla de Scooplab; ACCMLT y STATS suman por fase "
        "(se contrastan entre sí); JOIN con los tiempos fijos; EXTRA da ciclo y rendimiento. live_ciclo_scooplab.py crea el proyecto, "
        "agrega las tablas y corre la macro con ParseCommand(\"xrun ciclo.mac CICLO\"), sin puntero; " +
        ("resultado: ciclo de Datamine = Scooplab en los 4 casos y los 2 equipos (diferencia 0.0000 min) y ACCMLT = STATS. "
         "Trampas encontradas: XRUN pide el nombre relativo al proyecto, las macros leen 80 caracteres por línea y STATS ignora claves de texto."
         if dm else "exige ciclo de Datamine = Scooplab ± 0.01 min."),
        "<b>Convención de longitudes.</b> Scooplab mide cada borde con la pendiente nominal del tramo; con las cotas de los nodos la poligonal "
        "de la Rampa Fernando mide 0.21 m menos (las esquinas tienen la cota del punto medio del arco). Las tablas siguen a Scooplab."):
        E.append(Paragraph(txt, st["p"]))
        E.append(Spacer(1, 3))

    cap = os.path.join(CIC, "capturas", "studio_rf_vel.png")
    if os.path.exists(cap):
        E.append(Paragraph("5. Vista 3D en Studio RM", st["h2"]))
        E.append(Image(cap, width=17 * cm, height=17 * cm * 928 / 1552))
        E.append(Paragraph("Rampa Fernando, LH307: ejes (rfejes), curvas (rfcurvas), nodos (rfnodos) y la ruta coloreada por la velocidad que "
                           "calculó Datamine (rfvel: rojo ≤ 8 km/h, azul < 11.9, verde ≥ 11.9; índices COLOUR 2, 6 y 3 de la paleta de "
                           "Studio RM). Cargado por COM (IDmData.LoadFile) con tools/mostrar_caso.py y copiado de la ventana con PrintWindow, "
                           "sin capturar la pantalla. Trazo de diseño, no topografía.", st["nota"]))

    def pie(c, d):
        c.saveState()
        c.setFont("Helvetica", 7)
        c.setFillColor(GRIS)
        c.drawString(2 * cm, 1.1 * cm, "Datamine MCP · caso Scooplab · trazos de diseño, no topografía")
        c.drawRightString(A4[0] - 2 * cm, 1.1 * cm, "pág. %d" % d.page)
        c.restoreState()

    doc.build(E, onFirstPage=pie, onLaterPages=pie)
    print("escrito", out)


if __name__ == "__main__":
    main()
