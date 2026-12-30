#!/usr/bin/env python3
"""Prepara lo que se genera solo: la página del informe (plantilla.blood) y la versión en inglés (ingles/*.blood),
que sale del programa en español y de idiomas/ingles.txt.

Correrlo después de cambiar cualquier .blood o la página: python3 herramientas/generar.py
Si hay un texto nuevo sin traducir, lo dice y no escribe nada. Con --comprobar solo avisa si quedó algo desactualizado.
"""
import base64, glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from literales import traducir
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

NO_VAN = {"package.blood", "entrada.blood", "plantilla.blood", "sistema.blood"}
# Leen formatos de archivo: casi todo lo que llevan entre comillas es del formato. Se controla solo lo que parece una frase.
TECNICOS = {"hoja.blood", "huella.blood", "historia.blood", "comparar.blood", "leer.blood", "tipos.blood"}


def leer_diccionario():
    """Cada texto va entre barras, el español arriba y el inglés abajo. Después de "== igual ==" van los que no se traducen."""
    t = open("idiomas/ingles.txt", encoding="utf8").read()
    traducidos, resto = t.split("\n== página ==\n")
    _, iguales = resto.split("\n== igual ==\n")
    trozos = re.findall(r"^\|(.*?)\|$", traducidos, re.S | re.M)
    assert len(trozos) % 2 == 0, "hay un texto sin su par"
    d = {}
    for es, en in zip(trozos[::2], trozos[1::2]):
        assert es not in d or d[es] == en, f"dos traducciones para {es!r}"
        d[es] = en
        a, b = set(re.findall(r"\{\d+\}", es)), set(re.findall(r"\{\d+\}", en))
        assert b <= a, f"en {en!r} hay un dato que el español no tiene"
        # Lo único que puede faltar es "lo" o "la", que en inglés no hace falta.
        if b < a:
            perdidos.append((es, en))
    return d, set(re.findall(r"^\|(.*?)\|$", iguales, re.S | re.M))


def pagina(h):
    """La página del informe: ahí cada texto se cambia tal cual, con sus comillas."""
    t = open("idiomas/ingles.txt", encoding="utf8").read().split("\n== página ==\n")[1].split("\n== igual ==\n")[0]
    trozos = re.findall(r"^\|(.*?)\|$", t, re.M)
    pares = list(zip(trozos[::2], trozos[1::2]))
    # De la más larga a la más corta, y con una marca, para no traducir dos veces lo mismo.
    for k, (es, _) in sorted(enumerate(pares), key=lambda x: -len(x[1][0])):
        assert es in h, f"la página ya no dice {es!r}"
        h = h.replace(es, "\0%d\0" % k)
    h = re.sub("\0(\\d+)\0", lambda m: pares[int(m[1])][1], h)
    codigo = re.sub(r"/\*.*?\*/", "", h[h.index("<body>"):], flags=re.S)
    quedo = re.findall(r"'[^'\n]*[áéíóúñÁÉÍÓÚ¿¡][^'\n]*'", codigo)
    assert not quedo, f"falta traducir en la página: {quedo}"
    return h


def hay_letras(clave):
    return re.search(r"[^\W\d_]", re.sub(r"\{\d+\}|\\u\{\w+\}|\\[nt0]", "", clave)) is not None


perdidos, faltan, usados, traducidas = [], {}, set(), {}
DIC, IGUALES = leer_diccionario()


def archivo(nombre):
    s = open(nombre, encoding="utf8").read()

    def dar(clave):
        aca = f"{nombre}: {clave}"
        if aca in IGUALES:
            usados.add(aca)
            return clave
        for k in (aca, clave):
            if k in DIC:
                usados.add(k)
                traducidas.setdefault(clave, set()).add(nombre)
                return DIC[k]
        if clave in IGUALES or f"{nombre}: *" in IGUALES:
            usados.update((clave, f"{nombre}: *"))
        elif hay_letras(clave) and (nombre not in TECNICOS or re.search(r"[a-záéíóúñ]{2} [a-záéíóúñ]{2}", clave)):
            faltan.setdefault(nombre, []).append(clave)
        return clave
    s = traducir(s, dar)
    s = re.sub(r"^namespace linaje$", "namespace linaje_en", s, flags=re.M)
    s = re.sub(r"(?<![\w.\"/])linaje\.(?=[A-Za-z])", "linaje_en.", s)
    return s


def plantilla(h, espacio):
    letras = "\n".join(
        '@font-face { font-family: "Alegreya Sans"; font-weight: %d; src: url(data:font/woff2;base64,%s) format("woff2"); }'
        % (w, base64.b64encode(open(f"web/alegreya-sans-{w}.woff2", "rb").read()).decode()) for w in (400, 700))
    for m in ("/*LETRAS*/", "/*CASA*/", "/*DATOS*/null"):
        assert h.count(m) == 1, m
    h = h.replace("/*LETRAS*/", letras).replace("\\", "\\\\").replace('"', '\\"').replace("$", "$$")
    return f'namespace {espacio}\n\npub const PLANTILLA: str = "{h}"\n'


def main():
    salida = {}
    for f in sorted(glob.glob("*.blood")):
        if f not in NO_VAN and not f.endswith("_tests.blood"):
            salida[f] = archivo(f)
    if faltan:
        for f, l in faltan.items():
            print(f"## {f}")
            for c in dict.fromkeys(l):
                print(f"|{c}|")
        sys.exit(f"faltan traducir {sum(map(len, faltan.values()))} textos en idiomas/ingles.txt")
    sobran = [k for k in list(DIC) + sorted(IGUALES) if k not in usados]
    if sobran:
        print("ya no se usan:", *(repr(k[:70]) for k in sobran), sep="\n  ")
    web = open("web/informe.html", encoding="utf8").read()
    nuevos = {f"ingles/{f}": f"// Generado por herramientas/generar.py a partir de ../{f}. No editar acá.\n{s}" for f, s in salida.items()}
    aviso = "// Generado por herramientas/generar.py a partir de web/informe.html. No editar acá.\n"
    nuevos["plantilla.blood"] = aviso + plantilla(web, "linaje")
    nuevos["ingles/plantilla.blood"] = aviso + plantilla(pagina(web), "linaje_en")
    viejos = [f for f in glob.glob("ingles/*.blood") if f.replace("\\", "/") not in nuevos]
    cambian = [f for f, s in nuevos.items() if not os.path.exists(f) or open(f, encoding="utf8").read() != s]
    if "--comprobar" in sys.argv:
        sys.exit(f"desactualizados: {cambian + viejos}. Corré herramientas/generar.py" if cambian or viejos else 0)
    os.makedirs("ingles", exist_ok=True)
    for f in viejos:
        os.remove(f)
    for f in cambian:
        open(f, "w", encoding="utf8", newline="\n").write(nuevos[f])
    if "-v" in sys.argv:
        for es, en in perdidos:
            print("sin usar un dato:", es, "|", en)
        for k, l in sorted(traducidas.items()):
            if " " not in k:
                print(k, "en", *sorted(l))


main()
