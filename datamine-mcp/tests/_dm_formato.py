"""Lector propio y mínimo del formato binario .dm de Datamine, SOLO para comprobar en pruebas lo que devuelve DmFile.

Formato observado (archivos de precisión extendida, palabras de 8 bytes, páginas de 512 palabras = 4096 bytes):
- página 1, cabecera: palabras 0-1 nombre, 2-3 base, 4-19 descripción, 20-21 usuario, 25 número de campos, 26 última página,
  27 último registro en la última página; desde la 28, 7 palabras por campo: nombre (2), tipo ('N' / 'A'),
  posición en el registro (0 = implícito), palabra dentro del campo, sin uso, valor por defecto.
- páginas 2..n: registros seguidos desde el inicio de la página, floor(508 / largo) por página.
- texto: 4 caracteres por palabra en sus primeros 4 bytes, también en los registros (un campo de 24 caracteres declarados ocupa 3 palabras y guarda 12).
Si un archivo no cuadra con esto, `leer` lanza ValueError y la prueba lo informa: nunca reemplaza a DmFile.
"""
import struct

PAG = 512


def _txt(w):
    return w[:4].decode("latin1")


def leer(ruta):
    b = open(ruta, "rb").read()
    if len(b) % (PAG * 8):
        raise ValueError("tamaño %d no es múltiplo de 4096: no es de precisión extendida" % len(b))
    w = [b[i:i + 8] for i in range(0, len(b), 8)]
    d = lambda i: struct.unpack("<d", w[i])[0]  # noqa: E731
    desc = "".join(_txt(w[i]) for i in range(4, 20)).rstrip()
    nf, ultpag, ultreg = int(d(25)), int(d(26)), int(d(27))
    campos, i = [], 28
    while len(campos) < nf:  # la cabecera cuenta entradas: un campo alfanumérico largo ocupa una por palabra
        nombre = (_txt(w[i]) + _txt(w[i + 1])).strip()
        tipo = _txt(w[i + 2]).strip()
        pos, sub = int(d(i + 3)), int(d(i + 4))
        defecto = d(i + 6) if tipo == "N" else _txt(w[i + 6])
        campos.append({"nombre": nombre, "tipo": tipo, "pos": pos, "sub": sub, "defecto": defecto})
        i += 7
    # agrupar entradas de un mismo campo alfanumérico (sub 1, 2, 3…)
    fusion = []
    for c in campos:
        if c["sub"] > 1 and fusion and fusion[-1]["nombre"] == c["nombre"]:
            fusion[-1]["palabras"] += 1
            if c["tipo"] == "A" and isinstance(c["defecto"], str):
                fusion[-1]["defecto"] += c["defecto"]
        else:
            fusion.append(dict(c, palabras=1))
    largo = max((c["pos"] + c["palabras"] - 1 for c in fusion if c["pos"]), default=0)
    por_pag = 508 // largo if largo else 0
    filas = []
    for pag in range(2, ultpag + 1):
        n = por_pag if pag < ultpag else ultreg
        for r in range(n):
            base = (pag - 1) * PAG + r * largo
            fila = []
            for c in fusion:
                if not c["pos"]:
                    fila.append(c["defecto"])
                elif c["tipo"] == "N":
                    fila.append(d(base + c["pos"] - 1))
                else:
                    fila.append("".join(_txt(w[base + c["pos"] - 1 + k]) for k in range(c["palabras"])))
            filas.append(fila)
    return {"descripcion": desc, "campos": fusion, "filas": filas, "largo": largo}
