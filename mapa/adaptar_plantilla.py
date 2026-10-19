"""Copia la plantilla neutra del mapa (esquema mapa-mcp/1, hecha para el MCP de MinePlan) y la adapta a Datamine.

Origen: C:\\Dev-Rars\\softmin\\mapa-mineplan-mcp\\plantilla.html (solo se lee). Resultado: mapa\\plantilla.html, que se versiona.
Cambios: (1) textos que nombran MS3D o M122MF pasan a Studio RM; (2) tema Datamine encima de los tokens de la plantilla
(cinta azul de Office 2010 en claro y negra en oscuro, como los estilos BCGP que trae Studio RM; acento rojo anaranjado;
otras fuentes); (3) el fondo del visor dibuja una planta subterránea (vetas, niveles y una rampa) en vez de curvas de nivel.
Si la plantilla de origen cambia, se vuelve a correr este script.

Uso: .venv\\Scripts\\python.exe mapa\\adaptar_plantilla.py [ruta de la plantilla de origen]
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
ORIGEN = sys.argv[1] if len(sys.argv) > 1 else r"C:\Dev-Rars\softmin\mapa-mineplan-mcp\plantilla.html"
DESTINO = os.path.join(AQUI, "plantilla.html")

TEXTOS = [  # (texto de la plantilla, texto para Datamine); cada uno debe aparecer al menos una vez
    ('c.ms3d?"MS3D":"M122"', 'c.ms3d?"GUI":"proceso"'),
    ("<span class=\"ms\">MS3D</span>", "<span class=\"ms\">GUI</span>"),
    ("las live_* abren MS3D y no se corren sin pedido", "las live_* abren Studio RM y no se corren sin pedido"),
    (' sin MS3D · "+(caps.length-m)+" de MS3D"', ' sin la interfaz · "+(caps.length-m)+" de la interfaz"'),
    ("con su graficador (M122MF), sin abrir MS3D, y capturas de MS3D reutilizadas de pruebas anteriores",
     "con sus procesos de ploteo, sin abrir la interfaz, y capturas de Studio RM reutilizadas de pruebas anteriores"),
    ('c.ms3d?"Captura de MS3D":', 'c.ms3d?"Captura de Studio RM":'),
    ("no corrida (MS3D)", "no corrida (abre Studio RM)"),
    ('c.ms3d?"MS3D":"sin MS3D"', 'c.ms3d?"Studio RM":"sin interfaz"'),
    ("<b>Flujo minero</b>: 17 etapas de la exploración al cierre;", "<b>Flujo minero</b>: ${etapas.length} etapas;"),
    ('c.ms3d?"Captura de MS3D reutilizada":"Gráfico de "+esc(M.producto||"")+" sin MS3D"',
     'c.ms3d?"Captura de Studio RM reutilizada":"Gráfico de "+esc(M.producto||"")+" sin abrir la interfaz"'),
    ('<h2 class="vh">De la exploración al cierre</h2>', '<h2 class="vh">${esc(D.minero?.titulo||"Flujo minero")}</h2>'),
]

FUENTES = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo+Narrow:wght@500;600;700'
           '&family=Source+Sans+3:wght@400;500;600&family=Source+Code+Pro:wght@400;500&display=swap">\n')

TEMA = """<style id="tema-datamine">
/* Tema Datamine sobre la plantilla neutra: cinta tipo Studio RM (Office 2010 azul / negro), acento rojo anaranjado. */
:root{
  --chrome:#d3dfee; --band:#e9f0f9; --pane:#ffffff; --pane-2:#eef3fa; --line:#a9bcd6; --line-2:#d6e1ef;
  --ink:#13253c; --muted:#4f6179; --faint:#7d8ca0; --accent:#c4471c; --accent-ink:#ffffff; --sel:#fdf0c8; --sel-line:#e2b54d;
  --viewer-a:#33486b; --viewer-b:#060a12; --viewer-ink:#e8eef7; --viewer-muted:#a3b3c9; --viewer-line:rgba(170,195,230,.17); --viewer-pane:rgba(10,16,28,.74);
  --navy:#1d3f6e; --navy-2:#e6edf7;
  --display:"Archivo Narrow","Arial Narrow","Segoe UI",sans-serif;
  --ui:"Source Sans 3","Segoe UI",Tahoma,Arial,sans-serif;
  --mono:"Source Code Pro",Consolas,"Lucida Console",ui-monospace,monospace;
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --chrome:#262626; --band:#323232; --pane:#2d2d2d; --pane-2:#383838; --line:#151515; --line-2:#474747;
  --ink:#ececec; --muted:#adadad; --faint:#858585; --accent:#ec7a45; --accent-ink:#1a0d06; --sel:#5b4a1d; --sel-line:#c79a35;
  --viewer-a:#26354f; --viewer-b:#04070c; --navy:#a9c4ea; --navy-2:#283a52; color-scheme:dark}}
:root[data-theme="dark"]{
  --chrome:#262626; --band:#323232; --pane:#2d2d2d; --pane-2:#383838; --line:#151515; --line-2:#474747;
  --ink:#ececec; --muted:#adadad; --faint:#858585; --accent:#ec7a45; --accent-ink:#1a0d06; --sel:#5b4a1d; --sel-line:#c79a35;
  --viewer-a:#26354f; --viewer-b:#04070c; --navy:#a9c4ea; --navy-2:#283a52; color-scheme:dark}
.tabs{background:linear-gradient(var(--band),var(--chrome))}
.tab[aria-selected="true"]{background:linear-gradient(var(--pane),var(--pane-2))}
.ribbon{background:linear-gradient(var(--pane),var(--pane-2))}
.chipbtn:hover,.chipbtn[aria-pressed="true"]{background:linear-gradient(var(--sel),color-mix(in srgb,var(--sel) 70%,var(--sel-line)))}
.pane>header{background:linear-gradient(var(--band),var(--pane-2))}
.sigla{font-family:var(--display)}
</style>
"""

VISOR = """<script id="visor-datamine">
/* Fondo del visor: planta subterránea decorativa y determinista (dos vetas, galerías por nivel y una rampa). */
contornos=function(){const cv=document.getElementById("contornos"),vb=document.getElementById("vw");if(!cv||!vb)return;
  const w=vb.clientWidth,h=Math.max(10,vb.clientHeight-28),dpr=Math.min(2,window.devicePixelRatio||1);
  cv.width=w*dpr;cv.height=h*dpr;const x=cv.getContext("2d");x.scale(dpr,dpr);x.clearRect(0,0,w,h);
  const col=getComputedStyle(document.documentElement).getPropertyValue("--viewer-line").trim()||"rgba(170,195,230,.17)";
  x.strokeStyle=col;x.fillStyle=col;x.lineWidth=1;
  const veta=(y0,amp,fase)=>{x.beginPath();for(let px=0;px<=w;px+=8){const py=y0+amp*Math.sin(px/170+fase)+.4*amp*Math.sin(px/61+2*fase);px?x.lineTo(px,py):x.moveTo(px,py)}x.stroke()};
  for(let k=0;k<7;k++){veta(h*.32+k*5,h*.06,0.4);veta(h*.66+k*5,h*.05,2.1)}
  const niveles=6;for(let n=1;n<=niveles;n++){const y=h*n/(niveles+1);x.setLineDash([10,6]);x.beginPath();x.moveTo(w*.08,y);x.lineTo(w*.92,y);x.stroke();x.setLineDash([])}
  x.lineWidth=1.6;x.beginPath();const cx=w*.86;for(let n=0;n<=niveles;n++){const y=h*n/(niveles+1)+h*.02,dx=(n%2?-1:1)*w*.035;n?x.lineTo(cx+dx,y):x.moveTo(cx+dx,y)}x.stroke();
  x.lineWidth=1;for(let n=1;n<=niveles;n++){const y=h*n/(niveles+1);for(let px=w*.14;px<w*.8;px+=w*.11){x.fillRect(px-1,y-6,2,12)}}};
requestAnimationFrame(()=>requestAnimationFrame(contornos));
</script>
"""


def main():
    t = open(ORIGEN, encoding="utf-8").read()
    faltan = [a for a, _ in TEXTOS if a not in t]
    if faltan:
        raise SystemExit("la plantilla de origen cambió; no encuentro: " + " | ".join(faltan))
    for a, b in TEXTOS:
        t = t.replace(a, b)
    if t.count("</style>") < 1 or "<script>" not in t:
        raise SystemExit("plantilla sin </style> o sin <script>")
    i = t.index("</style>") + len("</style>")
    t = t[:i] + "\n" + FUENTES + TEMA + t[i:]
    j = t.rindex("</script>") + len("</script>")
    t = t[:j] + "\n" + VISOR + t[j:]
    t = "<!-- Adaptada por mapa/adaptar_plantilla.py desde la plantilla neutra mapa-mcp/1 del Mapa MinePlan MCP: no editar a mano -->\n" + t
    open(DESTINO, "w", encoding="utf-8").write(t)
    print(DESTINO, len(t) // 1024, "KB")


if __name__ == "__main__":
    sys.exit(main())
