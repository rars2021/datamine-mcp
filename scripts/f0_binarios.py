"""F0 · Inventario de binarios de Datamine (PE: .NET/nativo, arquitectura, exports, imports, typelib).

Salida: _inventario/binarios.csv y _inventario/nativo_exports.csv
Uso:    .venv\\Scripts\\python.exe scripts\\f0_binarios.py
"""
import csv
import os
import sys

import pefile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INV = os.path.join(RAIZ, "_inventario")
CARPETAS = [
    r"C:\Program Files\Datamine\StudioRM",
    r"C:\Program Files\Common Files\Datamine",
    r"C:\Program Files\Datamine\Data Source Drivers",
    r"C:\Program Files (x86)\Datamine",
    r"C:\Program Files (x86)\Common Files\Datamine",
]
EXT = (".exe", ".dll", ".ocx")
# Terceros conocidos: se listan pero no entran al mapa de funciones.
TERCEROS = ("mkl_", "bcg", "lf", "lt", "qt", "d3dx", "libi", "libmmd", "python3", "gdal", "ncsec", "lti_",
            "telerik", "syncfusion", "microsoft.", "ionic", "cplex", "gurobi", "lpsolve", "tbb", "zlib", "og1",
            "oc1", "oe1", "ot1", "sfl5", "rwux", "pthread", "svd", "svgt", "ftgl", "opcode", "system.",
            "polaris_geos", "xcrash", "bugzscout", "createdump", "sirotiff", "dmtiff", "dmjpeg", "dmbmp")


def version(pe):
    try:
        for fi in pe.FileInfo or []:
            for e in fi:
                if getattr(e, "Key", b"") == b"StringFileInfo":
                    for st in e.StringTable:
                        d = {k.decode(errors="ignore"): v.decode(errors="ignore") for k, v in st.entries.items()}
                        return d.get("FileVersion", ""), d.get("ProductName", ""), d.get("CompanyName", "")
    except Exception:
        pass
    return "", "", ""


def main():
    os.makedirs(INV, exist_ok=True)
    filas, exports = [], []
    vistos = set()
    for base in CARPETAS:
        for dp, _, fs in os.walk(base):
            for f in fs:
                if not f.lower().endswith(EXT):
                    continue
                ruta = os.path.join(dp, f)
                if ruta.lower() in vistos:
                    continue
                vistos.add(ruta.lower())
                fila = {"ruta": ruta, "nombre": f, "kb": os.path.getsize(ruta) // 1024,
                        "tercero": int(f.lower().startswith(TERCEROS))}
                try:
                    pe = pefile.PE(ruta, fast_load=True)
                    pe.parse_data_directories(directories=[
                        pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"],
                        pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                        pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_RESOURCE"]])
                    clr = pe.OPTIONAL_HEADER.DATA_DIRECTORY[14].VirtualAddress != 0
                    fila["tipo"] = "NET" if clr else "nativo"
                    fila["arq"] = {0x8664: "x64", 0x14C: "x86"}.get(pe.FILE_HEADER.Machine, hex(pe.FILE_HEADER.Machine))
                    fila["version"], fila["producto"], fila["empresa"] = version(pe)
                    exp = getattr(pe, "DIRECTORY_ENTRY_EXPORT", None)
                    nexp = 0
                    if exp:
                        for s in exp.symbols:
                            nombre = s.name.decode(errors="ignore") if s.name else f"#{s.ordinal}"
                            exports.append({"binario": f, "arq": fila["arq"], "ordinal": s.ordinal,
                                            "rva": hex(s.address), "nombre": nombre})
                            nexp += 1
                    fila["n_exports"] = nexp
                    imps = getattr(pe, "DIRECTORY_ENTRY_IMPORT", [])
                    fila["imports"] = ";".join(sorted({i.dll.decode(errors="ignore").lower() for i in imps}))
                    tlb = 0
                    for r in getattr(pe, "DIRECTORY_ENTRY_RESOURCE", None).entries if hasattr(pe, "DIRECTORY_ENTRY_RESOURCE") else []:
                        if r.name and str(r.name).upper() == "TYPELIB":
                            tlb = 1
                    fila["typelib"] = tlb
                    pe.close()
                except Exception as e:  # binario raro o protegido
                    fila["tipo"] = "error"
                    fila["arq"] = str(e)[:60]
                filas.append(fila)
    campos = ["nombre", "tipo", "arq", "kb", "tercero", "typelib", "n_exports", "version", "producto", "empresa",
              "ruta", "imports"]
    with open(os.path.join(INV, "binarios.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(filas, key=lambda x: x["ruta"].lower()))
    with open(os.path.join(INV, "nativo_exports.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, ["binario", "arq", "ordinal", "rva", "nombre"])
        w.writeheader()
        w.writerows(exports)
    propios = [f for f in filas if not f["tercero"]]
    print(f"binarios: {len(filas)} (propios {len(propios)}, .NET {sum(f.get('tipo') == 'NET' for f in filas)}, "
          f"con typelib {sum(f.get('typelib', 0) for f in filas)}); exports: {len(exports)}")


if __name__ == "__main__":
    sys.exit(main())
