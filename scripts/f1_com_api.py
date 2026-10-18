"""F1 · API COM de Datamine leída de las type libraries registradas (sin abrir Studio RM).

Salida: _inventario/com_api.json (typelib -> tipos -> miembros con firma y ayuda)
Uso:    .venv\\Scripts\\python.exe scripts\\f1_com_api.py
"""
import json
import os
import sys
import winreg

import pythoncom

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INV = os.path.join(RAIZ, "_inventario")
ALTERNAS = {"{28B3671B-894B-48F5-A773-ED04F71E75FE}": r"C:\Program Files\Datamine\StudioRM\Bin\StudioRM.exe"}
FILTRO = ("datamine", "dmfile", "dmrender", "dmviewx", "dmeditx", "scripting helper", "interface broker", "dsdie")

TKIND = {pythoncom.TKIND_ENUM: "enum", pythoncom.TKIND_RECORD: "record", pythoncom.TKIND_MODULE: "module",
         pythoncom.TKIND_INTERFACE: "interface", pythoncom.TKIND_DISPATCH: "dispatch",
         pythoncom.TKIND_COCLASS: "coclass", pythoncom.TKIND_ALIAS: "alias", pythoncom.TKIND_UNION: "union"}
VT = {2: "short", 3: "long", 4: "float", 5: "double", 6: "currency", 7: "date", 8: "BSTR", 9: "IDispatch",
      10: "SCODE", 11: "bool", 12: "VARIANT", 13: "IUnknown", 16: "char", 17: "byte", 18: "ushort", 19: "ulong",
      20: "int64", 21: "uint64", 22: "int", 23: "uint", 24: "void", 25: "HRESULT", 26: "ptr", 27: "SAFEARRAY",
      29: "userdef", 30: "LPSTR", 31: "LPWSTR"}
INVK = {1: "metodo", 2: "get", 4: "put", 8: "putref"}


def tipo(ti, td):
    """td = (vt, sub) de un ELEMDESC."""
    vt = td[0] if isinstance(td, tuple) else td
    if isinstance(td, tuple) and len(td) > 1 and td[1] is not None:
        sub = td[1]
        if vt == 26:
            return tipo(ti, sub) + "*"
        if vt == 27:
            return "SAFEARRAY(" + tipo(ti, sub) + ")"
        if vt == 29:
            try:
                return ti.GetRefTypeInfo(sub).GetDocumentation(-1)[0]
            except Exception:
                return "userdef"
    return VT.get(vt & 0xFFF, str(vt))


def typelibs():
    with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "TypeLib") as k:
        i = 0
        while True:
            try:
                guid = winreg.EnumKey(k, i)
            except OSError:
                break
            i += 1
            with winreg.OpenKey(k, guid) as kg:
                j = 0
                while True:
                    try:
                        ver = winreg.EnumKey(kg, j)
                    except OSError:
                        break
                    j += 1
                    try:
                        nombre = winreg.QueryValue(kg, ver)
                    except OSError:
                        continue
                    if any(f in (nombre or "").lower() for f in FILTRO):
                        for plat in ("0\\win64", "0\\win32"):
                            try:
                                ruta = winreg.QueryValue(kg, ver + "\\" + plat)
                                yield guid, ver, nombre, ruta
                                break
                            except OSError:
                                pass


def leer(ruta):
    tl = pythoncom.LoadTypeLib(ruta)
    tipos = []
    for i in range(tl.GetTypeInfoCount()):
        nom, doc, _, _ = tl.GetDocumentation(i)
        try:
            ti = tl.GetTypeInfo(i)
            ta = ti.GetTypeAttr()
        except Exception as e:  # tipo que depende de otra typelib que no carga en x64
            tipos.append({"nombre": nom, "tipo": "?", "ayuda": doc or "", "error": str(e), "miembros": []})
            continue
        t = {"nombre": nom, "tipo": TKIND.get(ta.typekind, str(ta.typekind)), "ayuda": doc or "", "guid": str(ta.iid),
             "miembros": []}
        if ta.typekind == pythoncom.TKIND_COCLASS:
            for k in range(ta.cImplTypes):
                t["miembros"].append({"implementa": ti.GetRefTypeInfo(ti.GetRefTypeOfImplType(k)).GetDocumentation(-1)[0]})
        if ta.typekind == pythoncom.TKIND_ENUM:
            for k in range(ta.cVars):
                vd = ti.GetVarDesc(k)
                t["miembros"].append({"nombre": ti.GetNames(vd.memid)[0], "valor": vd.value})
        for k in range(ta.cFuncs):
            fd = ti.GetFuncDesc(k)
            nombres = ti.GetNames(fd.memid)
            fnom, fdoc, _, _ = ti.GetDocumentation(fd.memid)
            params = []
            for p, ed in enumerate(fd.args):
                pn = nombres[p + 1] if p + 1 < len(nombres) else f"p{p}"
                flags = ed[1]
                params.append({"nombre": pn, "tipo": tipo(ti, ed[0]), "opcional": bool(flags & 16),
                               "salida": bool(flags & 2)})
            if fnom in ("QueryInterface", "AddRef", "Release", "GetTypeInfoCount", "GetTypeInfo", "GetIDsOfNames",
                        "Invoke"):
                continue
            t["miembros"].append({"nombre": fnom, "clase": INVK.get(fd.invkind, str(fd.invkind)), "dispid": fd.memid,
                                  "retorno": tipo(ti, fd.rettype[0]), "params": params, "ayuda": fdoc or ""})
        tipos.append(t)
    return tipos


def main():
    os.makedirs(INV, exist_ok=True)
    salida = []
    for guid, ver, nombre, ruta in typelibs():
        try:
            try:
                tipos = leer(ruta)
            except Exception:
                # La entrada win32 del registro de Studio RM no carga desde un proceso x64: leer el exe directo.
                alt = ALTERNAS.get(guid.upper())
                if not alt:
                    raise
                ruta, tipos = alt, leer(alt)
        except Exception as e:
            salida.append({"typelib": nombre, "guid": guid, "version": ver, "ruta": ruta, "error": str(e)})
            continue
        salida.append({"typelib": nombre, "guid": guid, "version": ver, "ruta": ruta, "tipos": tipos})
        nm = sum(len(t["miembros"]) for t in tipos)
        print(f"{nombre} ({ruta}): {len(tipos)} tipos, {nm} miembros")
    with open(os.path.join(INV, "com_api.json"), "w", encoding="utf-8") as fh:
        json.dump(salida, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.exit(main())
