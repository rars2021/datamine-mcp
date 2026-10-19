"""Reconstruye los IDL de Studio RM desde la ayuda (Doxygen, `index\\*_8idl_source.html`) y los resume en JSON.

La typelib de StudioRM.exe es SYS_WIN32 y no se lee desde x64 (HECHOS); la ayuda trae el código fuente de los IDL:
StudioCore, Studio, EwCore, EwCommonData, DmFile, DmLegendService e ISTS. Escribe:
  _inventario\\idl\\<Nombre>.idl     el IDL tal cual (sin números de línea)
  _inventario\\com_idl.json         interfaces (uuid, base, dual, helpstring, miembros con dispid, tipo, parámetros,
                                    retorno, helpstring), dispinterfaces de eventos, coclases y enums
Uso: python -I tools\\extraer_idl.py
"""
import html
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUENTE = os.path.join(RAIZ, "KB_Datamine", "_ayuda_decompilada", "index")
INV = os.path.join(RAIZ, "_inventario")
SALIDA_IDL = os.path.join(INV, "idl")


def html_a_idl(ruta):
    t = open(ruta, encoding="utf-8", errors="replace").read()
    lineas = []
    for m in re.finditer(r'<div class="line">(.*?)</div>', t, flags=re.S):
        s = re.sub(r'<span class="lineno">.*?</span>', "", m.group(1), count=1, flags=re.S)
        s = html.unescape(re.sub(r"<[^>]+>", "", s))
        lineas.append(s[1:] if s.startswith("\xa0") else s)
    return "\n".join(lineas) + "\n"


def sin_comentarios(s):
    out, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c == '"':
            j = i + 1
            while j < n and s[j] != '"':
                j += 2 if s[j] == "\\" else 1
            out.append(s[i:j + 1])
            i = j + 1
        elif s.startswith("//", i):
            j = s.find("\n", i)
            i = n if j < 0 else j
        elif s.startswith("/*", i):
            j = s.find("*/", i + 2)
            i = n if j < 0 else j + 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def cierre(s, i, a, b):
    """Índice del cierre que balancea s[i] == a (respeta comillas)."""
    nivel, q = 0, False
    for j in range(i, len(s)):
        c = s[j]
        if c == '"':
            q = not q
        elif not q and c == a:
            nivel += 1
        elif not q and c == b:
            nivel -= 1
            if nivel == 0:
                return j
    raise ValueError("sin cierre desde %d" % i)


def partir(s, sep=";"):
    partes, nivel, q, ini = [], 0, False, 0
    for j, c in enumerate(s):
        if c == '"':
            q = not q
        elif not q and c in "([{":
            nivel += 1
        elif not q and c in ")]}":
            nivel -= 1
        elif not q and nivel == 0 and c == sep:
            partes.append(s[ini:j])
            ini = j + 1
    partes.append(s[ini:])
    return [p.strip() for p in partes if p.strip()]


def atributos(texto):
    """'[a, b(x), helpstring("..")] resto' -> (lista de atributos, resto)."""
    texto = texto.strip()
    if not texto.startswith("["):
        return [], texto
    j = cierre(texto, 0, "[", "]")
    return partir(texto[1:j], ","), texto[j + 1:].strip()


def valor(attrs, clave):
    for a in attrs:
        m = re.match(r"%s\s*\((.*)\)$" % clave, a, flags=re.S)
        if m:
            v = m.group(1).strip()
            return v[1:-1] if v.startswith('"') and v.endswith('"') else v
    return None


def parametros(texto):
    ps = []
    for p in partir(texto, ","):
        at, resto = atributos(p)
        if resto == "void" or not resto:
            continue
        m = re.match(r"(.*?)(\w+)\s*(\[\s*\])?$", resto, flags=re.S)
        tipo, nombre = (m.group(1).strip(), m.group(2)) if m else (resto, "")
        ps.append({"nombre": nombre, "tipo": " ".join(tipo.split()), "dir": [a for a in at if a in ("in", "out", "retval", "optional", "lcid")],
                   "defecto": valor(at, "defaultvalue")})
    return ps


def miembros(cuerpo, seccion=None):
    out = []
    for d in partir(cuerpo):
        at, resto = atributos(d)
        m = re.match(r"(.*?)\b(\w+)\s*\((.*)\)\s*$", resto, flags=re.S)
        if m:
            ps = parametros(m.group(3))
            ret = next((p["tipo"].rstrip("* ").strip() for p in ps if "retval" in p["dir"]), m.group(1).strip())
            clase = next((a for a in at if a in ("propget", "propput", "propputref")), "method")
            out.append({"nombre": m.group(2), "clase": clase, "dispid": valor(at, "id"), "helpstring": valor(at, "helpstring") or "",
                        "params": [p for p in ps if "retval" not in p["dir"]], "retorno": ret,
                        "hidden": "hidden" in at, "restricted": "restricted" in at})
        elif seccion == "properties":
            mp = re.match(r"(.*?)(\w+)\s*$", resto, flags=re.S)
            if mp:
                out.append({"nombre": mp.group(2), "clase": "property", "dispid": valor(at, "id"), "helpstring": valor(at, "helpstring") or "",
                            "params": [], "retorno": " ".join(mp.group(1).split())})
    return out


def analizar(idl, nombre):
    s = sin_comentarios(idl)
    res = {"interfaces": [], "dispinterfaces": [], "coclases": [], "enums": [], "library": None}
    m = re.search(r"\blibrary\s+(\w+)", s)
    if m:
        res["library"] = m.group(1)
    pat = re.compile(r"\b(interface|dispinterface|coclass)\s+(\w+)\s*(?::\s*(\w+))?\s*\{|\btypedef\b|\benum\s+(\w+)\s*\{")
    i = 0
    while True:
        m = pat.search(s, i)
        if not m:
            break
        # bloque de atributos inmediatamente anterior
        k = m.start() - 1
        while k >= 0 and s[k].isspace():
            k -= 1
        at = []
        if k >= 0 and s[k] == "]":
            nivel, q, j = 0, False, k
            while j >= 0:
                c = s[j]
                if c == '"':
                    q = not q
                elif not q and c == "]":
                    nivel += 1
                elif not q and c == "[":
                    nivel -= 1
                    if nivel == 0:
                        break
                j -= 1
            at, _ = atributos(s[j:k + 1])
        if m.group(0) == "typedef":
            mt = re.compile(r"typedef\s*(\[.*?\])?\s*enum\s+(\w+)?\s*\{", re.S).match(s, m.start())
            if not mt:
                i = m.end()
                continue
            a2, _ = atributos(mt.group(1) or "")
            ini = mt.end() - 1
            fin = cierre(s, ini, "{", "}")
            nom = re.match(r"\s*(\w+)", s[fin + 1:])
            vals = []
            for v in partir(s[ini + 1:fin], ","):
                _, v = atributos(v)
                n, _, x = v.partition("=")
                vals.append({"nombre": n.strip(), "valor": x.strip() or None})
            res["enums"].append({"nombre": nom.group(1) if nom else mt.group(2), "helpstring": valor(a2, "helpstring") or "",
                                 "uuid": valor(a2, "uuid"), "valores": vals})
            i = fin + 1
            continue
        if m.group(4):          # enum sin typedef
            ini = m.end() - 1
            fin = cierre(s, ini, "{", "}")
            res["enums"].append({"nombre": m.group(4), "helpstring": valor(at, "helpstring") or "", "uuid": valor(at, "uuid"),
                                 "valores": [{"nombre": v.partition("=")[0].strip(), "valor": v.partition("=")[2].strip() or None}
                                             for v in partir(s[ini + 1:fin], ",")]})
            i = fin + 1
            continue
        tipo, nom, base = m.group(1), m.group(2), m.group(3)
        ini = m.end() - 1
        fin = cierre(s, ini, "{", "}")
        cuerpo = s[ini + 1:fin]
        comun = {"nombre": nom, "uuid": valor(at, "uuid"), "helpstring": valor(at, "helpstring") or "", "idl": nombre}
        if tipo == "interface":
            res["interfaces"].append(dict(comun, base=base, dual="dual" in at, oleautomation="oleautomation" in at,
                                          hidden="hidden" in at, miembros=miembros(cuerpo)))
        elif tipo == "dispinterface":
            ms = []
            for sec, txt in re.findall(r"(properties|methods)\s*:(.*?)(?=(?:properties|methods)\s*:|$)", cuerpo, flags=re.S):
                ms += miembros(txt, sec)
            res["dispinterfaces"].append(dict(comun, miembros=ms))
        else:
            ifs = []
            for d in partir(cuerpo):
                a3, r3 = atributos(d)
                mm = re.match(r"(interface|dispinterface)\s+(\w+)", r3)
                if mm:
                    ifs.append({"nombre": mm.group(2), "tipo": mm.group(1), "default": "default" in a3, "source": "source" in a3})
            res["coclases"].append(dict(comun, interfaces=ifs, noncreatable="noncreatable" in at))
        i = fin + 1
    return res


def main():
    os.makedirs(SALIDA_IDL, exist_ok=True)
    total = {"idl": [], "interfaces": [], "dispinterfaces": [], "coclases": [], "enums": []}
    for f in sorted(os.listdir(FUENTE)):
        if not f.endswith("_8idl_source.html"):
            continue
        nombre = f[: -len("_8idl_source.html")]
        idl = html_a_idl(os.path.join(FUENTE, f))
        with open(os.path.join(SALIDA_IDL, nombre + ".idl"), "w", encoding="utf-8") as fh:
            fh.write(idl)
        r = analizar(idl, nombre)
        for k in ("interfaces", "dispinterfaces", "coclases", "enums"):
            for x in r[k]:
                x.setdefault("idl", nombre)
            total[k] += r[k]
        total["idl"].append({"nombre": nombre, "library": r["library"], "lineas": idl.count("\n"), "fuente": "index\\" + f,
                             "interfaces": len(r["interfaces"]), "dispinterfaces": len(r["dispinterfaces"]),
                             "coclases": len(r["coclases"]), "enums": len(r["enums"]),
                             "miembros": sum(len(x["miembros"]) for x in r["interfaces"])})
    with open(os.path.join(INV, "com_idl.json"), "w", encoding="utf-8") as fh:
        json.dump(total, fh, ensure_ascii=False, indent=1)
    for x in total["idl"]:
        print("%-16s %-18s %5d líneas · %3d interfaces (%4d miembros) · %2d eventos · %2d coclases · %3d enums" % (
            x["nombre"], x["library"], x["lineas"], x["interfaces"], x["miembros"], x["dispinterfaces"], x["coclases"], x["enums"]))
    print("escrito", os.path.join(INV, "com_idl.json"))


if __name__ == "__main__":
    sys.exit(main())
