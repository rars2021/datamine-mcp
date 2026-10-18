"""Tablero HTML del mapa de funciones -> _salidas/mapa/mapa_funciones.html (autocontenido, sin red)."""
import html
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPA = os.path.join(RAIZ, "datamine-mcp", "server", "recetas", "funciones.json")
OUT = os.path.join(RAIZ, "_salidas", "mapa", "mapa_funciones.html")
ESTADOS = ["registrado", "validado", "definido", "planeado", "descartado"]
COLOR = {"registrado": "#1f6f43", "validado": "#3f8f5f", "definido": "#2b5797", "planeado": "#9a7b1c", "descartado": "#888"}


def main():
    fs = json.load(open(MAPA, encoding="utf-8"))
    canales = sorted({f["canal"] for f in fs})
    resumen = "".join(
        "<tr><td>{}</td>{}<td>{}</td></tr>".format(
            c, "".join(f"<td>{sum(1 for f in fs if f['canal'] == c and f['estado'] == e) or ''}</td>" for e in ESTADOS),
            sum(1 for f in fs if f["canal"] == c)) for c in canales)
    filas = "".join(
        "<tr data-c='{c}' data-e='{e}'><td>{c}</td><td>{n}</td><td style='color:{col}'>{e}</td><td>{d}</td><td><code>{v}</code></td>"
        "<td>{t}</td><td>{o}</td></tr>".format(
            c=f["canal"], n=html.escape(f["nombre"]), e=f["estado"], col=COLOR[f["estado"]], d=html.escape(f["desc"]),
            v=html.escape(f["via"]), t=html.escape(", ".join(f["tools"])), o=html.escape(f["origen"])) for f in fs)
    vivas = [f for f in fs if f["estado"] != "descartado"]
    reg = sum(f["estado"] == "registrado" for f in fs)
    doc = f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Mapa de funciones · Datamine MCP</title>
<style>body{{font:13px Helvetica,Arial,sans-serif;margin:16px;color:#1b2a41;background:#fff}}h1{{font-size:18px;color:#14284b}}
table{{border-collapse:collapse}}td,th{{border-bottom:1px solid #ddd;padding:3px 6px;text-align:left;vertical-align:top}}
th{{background:#14284b;color:#fff}}code{{font-size:11px}}#f{{margin:10px 0}}</style></head><body>
<h1>Mapa de funciones de Datamine Studio RM 1.3.36</h1>
<p>{len(fs)} funciones · {len(vivas)} vivas · {reg} registradas ({100 * reg / max(1, len(vivas)):.1f} %)</p>
<table><tr><th>canal</th>{''.join(f'<th>{e}</th>' for e in ESTADOS)}<th>total</th></tr>{resumen}</table>
<div id="f">Filtro: <input id="q" placeholder="texto"> <select id="c"><option value="">canal</option>{''.join(f'<option>{c}</option>' for c in canales)}</select>
<select id="e"><option value="">estado</option>{''.join(f'<option>{e}</option>' for e in ESTADOS)}</select></div>
<table id="t"><tr><th>canal</th><th>función</th><th>estado</th><th>descripción</th><th>vía</th><th>tools</th><th>origen</th></tr>{filas}</table>
<script>const q=document.getElementById('q'),c=document.getElementById('c'),e=document.getElementById('e');
function f(){{const s=q.value.toLowerCase();for(const r of document.querySelectorAll('#t tr[data-c]')){{r.style.display=
(!c.value||r.dataset.c==c.value)&&(!e.value||r.dataset.e==e.value)&&(!s||r.textContent.toLowerCase().includes(s))?'':'none'}}}}
[q,c,e].forEach(x=>x.addEventListener('input',f));</script></body></html>"""
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(doc)
    print(OUT)


if __name__ == "__main__":
    sys.exit(main())
