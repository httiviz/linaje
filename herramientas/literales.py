"""Encuentra los textos entre comillas del código Blood, para poder traducirlos sin tocar el resto."""


def _codigo(s, j):
    """`j` está justo después de "${": devuelve dónde cierra y los textos que hay adentro."""
    hondo, adentro = 1, []
    while True:
        c = s[j]
        if c == '"':
            t = texto(s, j)
            adentro.append(t)
            j = t["fin"]
            continue
        if c == "{":
            hondo += 1
        elif c == "}":
            hondo -= 1
            if not hondo:
                return j, adentro
        j += 1


def texto(s, i):
    """El texto que empieza en la comilla `i`: sus partes fijas y, entre medio, lo que se calcula."""
    j, partes, fijo = i + 1, [], i + 1
    while s[j] != '"':
        if s[j] == "\\" or s.startswith("$$", j):
            j += 2
        elif s.startswith("${", j):
            partes.append(("fijo", s[fijo:j]))
            fin, adentro = _codigo(s, j + 2)
            partes.append(("cuenta", j, fin + 1, adentro))
            j = fijo = fin + 1
        elif s[j] == "$" and (s[j + 1].isalpha() or s[j + 1] == "_"):
            partes.append(("fijo", s[fijo:j]))
            k = j + 1
            while s[k].isalnum() or s[k] == "_":
                k += 1
            partes.append(("cuenta", j, k, []))
            j = fijo = k
        else:
            j += 1
    partes.append(("fijo", s[fijo:j]))
    n, clave = 0, ""
    for p in partes:
        if p[0] == "fijo":
            clave += p[1]
        else:
            n += 1
            clave += "{%d}" % n
    return {"desde": i, "fin": j + 1, "clave": clave, "cuentas": [p for p in partes if p[0] == "cuenta"]}


def textos(s):
    """Todos los textos de un archivo, sin mirar los comentarios ni las letras sueltas entre comillas simples."""
    r, i = [], 0
    while i < len(s):
        if s.startswith("//", i):
            i = s.index("\n", i)
        elif s[i] == '"':
            t = texto(s, i)
            r.append(t)
            i = t["fin"]
        elif s[i] == "'":
            i += 4 if s[i + 1] == "\\" else 3
            while s[i - 1] != "'":
                i += 1
        else:
            i += 1
    return r


def traducir(s, dar):
    """Cambia cada texto por lo que diga `dar(clave)`, que recibe y devuelve la forma con {1}, {2}..."""
    def uno(t):
        cuentas = []
        for _, a, b, adentro in t["cuentas"]:
            trozo, desde = "", a
            for h in adentro:
                trozo += s[desde:h["desde"]] + uno(h)
                desde = h["fin"]
            trozo += s[desde:b]
            cuentas.append(trozo)
        nuevo = dar(t["clave"])
        for k, c in enumerate(cuentas):
            # Un "$x" pegado a una letra tiene que pasar a "${x}".
            if not c.startswith("${"):
                c = "${" + c[1:] + "}"
            nuevo = nuevo.replace("{%d}" % (k + 1), "\0%d\0" % k)
            cuentas[k] = c
        for k, c in enumerate(cuentas):
            nuevo = nuevo.replace("\0%d\0" % k, c)
        return '"' + nuevo + '"'
    r, desde = "", 0
    for t in textos(s):
        r += s[desde:t["desde"]] + uno(t)
        desde = t["fin"]
    return r + s[desde:]
