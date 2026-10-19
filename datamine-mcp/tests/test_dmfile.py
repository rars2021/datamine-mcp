"""DmFile (COM de 64 bits de Datamine, sin abrir Studio RM) contra un lector propio del formato .dm: lectura de 7 tablas
de los tutoriales de Datamine (sondajes, strings, wireframes, modelo de bloques) fila por fila y campo por campo, navegación
con DmTable y DmTableADO, esquema en XML, y escritura de tablas nuevas (DmTable y DmTableADO) releídas con el lector.
Trabaja sobre copias en _salidas/pruebas_dmfile; comprueba al final que los originales no cambiaron.
Cada línea OK nombra entre corchetes las funciones del mapa que comprueba (tools/subir_por_prueba.py las usa)."""
import glob
import hashlib
import os
import shutil
import struct
import sys
import time
import xml.etree.ElementTree as ET

import win32com.client as w

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _dm_formato as F  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TRAB = os.path.join(RAIZ, "_salidas", "pruebas_dmfile", time.strftime("%Y%m%d_%H%M%S"))
TUT = r"C:\Database\DMTutorials\Data\VBOP\Datamine"
BL = r"C:\Program Files\Datamine\StudioRM\Html\scripting\commands\Blast Layout\Data"
ORIGEN = [os.path.join(TUT, n) for n in ("COMPS5.dm", "roadstring.dm", "lodetr.dm", "lodept.dm")] + \
         [os.path.join(BL, n) for n in ("320-002-model.dm", "topo-tr.dm", "exploration-holes.dm")]
fallas = 0


def check(cond, ids, texto):
    global fallas
    print(("OK " if cond else "FALLA ") + "[%s] %s" % (",".join("archivo:" + i for i in ids), texto))
    fallas += not cond


def nota(texto):
    print("NOTA " + texto)


def igual(a, b):
    if isinstance(a, str) or isinstance(b, str):
        return str(a).rstrip() == str(b).rstrip()
    return a == b or abs(a - b) <= 1e-9 * max(1.0, abs(a))


def sha(p):
    return hashlib.sha1(open(p, "rb").read()).hexdigest()


os.makedirs(TRAB, exist_ok=True)
origen = [p for p in ORIGEN if os.path.exists(p)]
huellas = {p: sha(p) for p in origen}
copias = []
for p in origen:
    shutil.copy2(p, TRAB)
    copias.append(os.path.join(TRAB, os.path.basename(p)))
check(len(copias) >= 5, ["IDmTable.Open"], "%d tablas de Datamine copiadas a %s" % (len(copias), TRAB))

tot = {"filas": 0, "celdas": 0, "dif": 0, "num": 0, "txt": 0, "dif_tipo": 0, "nav": 0, "ado_dif": 0, "xml": 0, "idx": 0}
for p in copias:
    nom = os.path.basename(p)
    ref = F.leer(p)
    t = w.Dispatch("DmFile.DmTable")
    t.Open(p, 1)
    sc = t.Schema
    n, nf = t.GetRowCount(), sc.FieldCount
    ok_esq = n == len(ref["filas"]) and nf == len(ref["campos"]) and sc.Description.rstrip() == ref["descripcion"].rstrip()
    for i, c in enumerate(ref["campos"], 1):
        ok_esq &= sc.GetFieldName(i) == c["nombre"]
        ok_esq &= sc.GetFieldType(i) == (2 if c["tipo"] == "N" else 3)
        ok_esq &= bool(sc.IsFieldImplicit(i)) == (c["pos"] == 0)
        ok_esq &= sc.GetFieldSize(i) == 8 * c["palabras"]
        if c["tipo"] == "N":
            ok_esq &= igual(sc.GetFieldDefault(i), c["defecto"])
        tot["idx"] += sc.GetFieldIndex(c["nombre"]) == i
    check(ok_esq, ["IDmTable.Schema", "IDmTable.GetRowCount", "IDmSchema.FieldCount", "IDmSchema.GetFieldName", "IDmSchema.GetFieldType",
                   "IDmSchema.IsFieldImplicit", "IDmSchema.GetFieldSize", "IDmSchema.GetFieldDefault", "IDmSchema.Description"],
          "%s: %d filas x %d campos, nombres, tipos, implícitos, tamaños, defaults y descripción = lector" % (nom, n, nf))
    root = ET.fromstring(sc.GetSchemaAsXML())
    xf = list(root.iter("DmField"))
    ok_xml = [x.get("name") for x in xf] == [c["nombre"] for c in ref["campos"]] and \
        [x.get("type") for x in xf] == ["numeric" if c["tipo"] == "N" else "alphanumeric" for c in ref["campos"]] and \
        (root.get("precision") == "extended") == bool(sc.DoublePrecision)
    tot["xml"] += ok_xml
    t.GetFirstRow()
    for r in range(n):
        for j in range(1, nf + 1):
            v, e = t.GetColumn(j), ref["filas"][r][j - 1]
            tot["celdas"] += 1
            if not igual(v, e):
                tot["dif"] += 1
            if ref["campos"][j - 1]["tipo"] == "N":
                tot["num"] += 1
                if not igual(t.GetColumnAsDouble(j), e) or abs(t.GetColumnAsFloat(j) - struct.unpack("<f", struct.pack("<f", e))[0]) > 1e-6 * max(1, abs(e)):
                    tot["dif_tipo"] += 1
            else:
                tot["txt"] += 1
                if t.GetColumnAsString(j).rstrip() != e.rstrip():
                    tot["dif_tipo"] += 1
        t.GetNextRow()
    tot["filas"] += n
    eof = bool(t.EOF)
    t.GetLastRow()
    nav = t.GetCurrentRow() == n and all(igual(t.GetColumn(j), ref["filas"][-1][j - 1]) for j in range(1, nf + 1))
    if n > 1:
        t.GetPreviousRow()
        nav &= t.GetCurrentRow() == n - 1 and igual(t.GetColumn(1), ref["filas"][-2][0])
    k = max(1, n // 2)
    t.GetRowAt(k)
    nav &= t.GetCurrentRow() == k and igual(t.GetColumn(1), ref["filas"][k - 1][0])
    t.GetFirstRow()
    nav &= t.GetCurrentRow() == 1 and not t.BOF and eof
    tot["nav"] += nav
    t.Close()
    a = w.Dispatch("DmFile.DmTableADO")
    a.Open(p, 1)
    a.MoveFirst()
    dif = 0 if a.GetRowCount() == n and a.Schema.FieldCount == nf else 1
    for r in range(n):
        dif += any(not igual(a.GetColumn(j), ref["filas"][r][j - 1]) for j in range(1, nf + 1))
        dif += not igual(a.GetNamedColumn(ref["campos"][0]["nombre"]), ref["filas"][r][0])
        a.MoveNext()
    dif += not a.EOF
    a.MoveLast()
    dif += a.GetCurrentRow() != n
    if n > 1:
        a.MovePrevious()
        dif += a.GetCurrentRow() != n - 1
    a.MoveTo(k)
    dif += a.GetCurrentRow() != k or not igual(a.GetColumn(1), ref["filas"][k - 1][0])
    a.Close()
    tot["ado_dif"] += dif

m = len(copias)
check(tot["dif"] == 0, ["IDmTable.GetFirstRow", "IDmTable.GetNextRow", "IDmTable.GetColumn", "IDmTable.EOF", "IDmTable.Close"],
      "%d filas, %d celdas leídas con DmTable = lector propio (diferencias %d)" % (tot["filas"], tot["celdas"], tot["dif"]))
check(tot["dif_tipo"] == 0, ["IDmTable.GetColumnAsDouble", "IDmTable.GetColumnAsFloat", "IDmTable.GetColumnAsString"],
      "%d celdas numéricas como double y float, %d de texto como string = lector (diferencias %d)" % (tot["num"], tot["txt"], tot["dif_tipo"]))
check(tot["nav"] == m, ["IDmTable.GetLastRow", "IDmTable.GetPreviousRow", "IDmTable.GetRowAt", "IDmTable.GetCurrentRow", "IDmTable.BOF"],
      "navegación (última, anterior, fila k, primera; BOF/EOF) correcta en %d de %d tablas" % (tot["nav"], m))
check(tot["idx"] == sum(len(F.leer(p)["campos"]) for p in copias), ["IDmSchema.GetFieldIndex"], "GetFieldIndex devuelve la posición de cada campo")
check(tot["xml"] == m, ["IDmSchema.GetSchemaAsXML", "IDmSchema.DoublePrecision"], "GetSchemaAsXML: campos, tipos y precisión = lector en %d de %d" % (tot["xml"], m))
check(tot["ado_dif"] == 0, ["IDmTableADO.Open", "IDmTableADO.Close", "IDmTableADO.Schema", "IDmTableADO.GetRowCount", "IDmTableADO.MoveFirst",
                            "IDmTableADO.MoveNext", "IDmTableADO.MoveLast", "IDmTableADO.MovePrevious", "IDmTableADO.MoveTo",
                            "IDmTableADO.GetColumn", "IDmTableADO.GetNamedColumn", "IDmTableADO.GetCurrentRow", "IDmTableADO.EOF"],
      "DmTableADO lee las mismas %d filas y navega igual (diferencias %d)" % (tot["filas"], tot["ado_dif"]))
absent = w.Dispatch("DmFile.DmSchema").SpecialValueAbsent
defs = [c["defecto"] for p in copias for c in F.leer(p)["campos"] if c["tipo"] == "N"]
cerca = lambda a, b: abs(a - b) <= 1e-6 * abs(b)  # noqa: E731  (unos archivos lo guardan en doble, otros vienen de simple)
check(cerca(absent, -1e30) and sum(cerca(d, absent) for d in defs) > 0, ["IDmSchema.SpecialValueAbsent"],
      "valor ausente %r = default guardado en %d campos de los archivos" % (absent, sum(cerca(d, absent) for d in defs)))

# escritura con DmTable
p = os.path.join(TRAB, "escrita_dmtable.dm")
s = w.Dispatch("DmFile.DmSchema")
s.DoublePrecision = True
s.AddNumericColumn("X", -1e30, 0)
s.AddNumericColumn("Y", 0.0, 0)
s.AddStringColumn("NOMBRE", 8, "", 0)
s.AddNumericColumn("XINC", 5.0, 1)
s.AddNumericColumn("F", 0.0, 0)
s.Description = "prueba del MCP de Datamine"
t = w.Dispatch("DmFile.DmTable")
t.Create(p, s)
datos = [(100.0 + i, float(i * i), "R%02d" % i, 0.25 * i) for i in range(1, 8)]
for x, y, nm, f in datos:
    t.AddRow()
    t.SetColumnDouble(1, x)
    t.SetColumn(2, y)
    t.SetColumnString(3, nm)
    t.SetColumnFloat(5, f)
t.FlushChanges()
t.Close()
r = F.leer(p)
ok = [c["nombre"] for c in r["campos"]] == ["X", "Y", "NOMBRE", "XINC", "F"] and r["descripcion"].rstrip() == "prueba del MCP de Datamine" and \
    [c["pos"] == 0 for c in r["campos"]] == [False, False, False, True, False] and \
    all(igual(fr[0], x) and igual(fr[1], y) and fr[2].rstrip() == nm and igual(fr[3], 5.0) and igual(fr[4], f) for fr, (x, y, nm, f) in zip(r["filas"], datos)) \
    and len(r["filas"]) == len(datos)
check(ok, ["IDmSchema.AddNumericColumn", "IDmSchema.AddStringColumn", "IDmSchema.Description[put]", "IDmSchema.DoublePrecision[put]",
           "IDmTable.Create", "IDmTable.AddRow", "IDmTable.SetColumn", "IDmTable.SetColumnDouble", "IDmTable.SetColumnString",
           "IDmTable.SetColumnFloat", "IDmTable.FlushChanges"],
      "tabla nueva de %d filas escrita con DmTable y releída con el lector: campos, implícito, descripción y valores" % len(r["filas"]))
t = w.Dispatch("DmFile.DmTable")
t.Open(p, 0)
t.Sort(2, False)
t.FlushChanges()
try:
    t.DeleteRow(2)
    nota("DeleteRow no dio error")
except Exception as e:  # noqa: BLE001
    nota("DmTable.DeleteRow falla en este equipo: %s" % (getattr(e, "excepinfo", None) or [None, None, str(e)])[2])
t.Close()
ys = [fr[1] for fr in F.leer(p)["filas"]]
check(ys == sorted([d[1] for d in datos], reverse=True), ["IDmTable.Sort"], "Sort(Y, descendente) deja Y = %s" % ys)

# escritura con DmTableADO (solo numéricos: al crear con ADO las columnas de texto no quedan accesibles)
p = os.path.join(TRAB, "escrita_ado.dm")
s = w.Dispatch("DmFile.DmSchema")
s.DoublePrecision = True
s.AddNumericColumn("X", -1e30, 0)
s.AddNumericColumn("Y", 0.0, 0)
a = w.Dispatch("DmFile.DmTableADO")
a.Create(p, s)
datos = [(7.5, 8.5), (9.5, 1.5), (11.0, 2.0)]
for x, y in datos:
    a.AddRow()
    a.SetNamedColumn("X", x)
    a.SetColumn(2, y)
    a.Update()
a.Close()
r = F.leer(p)
check(len(r["filas"]) == 3 and all(igual(fr[0], x) and igual(fr[1], y) for fr, (x, y) in zip(r["filas"], datos)),
      ["IDmTableADO.Create", "IDmTableADO.AddRow", "IDmTableADO.SetNamedColumn", "IDmTableADO.SetColumn", "IDmTableADO.Update"],
      "tabla nueva escrita con DmTableADO y releída con el lector: %s" % [fr[:2] for fr in r["filas"]])

cambiados = [p for p, h in huellas.items() if sha(p) != h]
check(not cambiados, ["IDmTable.Open"], "los %d originales no cambiaron (SHA-1)" % len(huellas) + (": %s" % cambiados if cambiados else ""))
sys.exit(1 if fallas else 0)
