#!/usr/bin/env python3
"""Inventa versiones de un documento con historia conocida y controla lo que dice Linaje de los archivos sueltos.

Uso: python3 pruebas/azar_sueltos.py [segundos] [semilla]

Para cada grupo comprueba:
  1. la cuenta de renglones que faltan es la que da una cuenta aparte;
  2. si dice que se puede borrar sin avisar nada, lo que dice ese archivo está en los que nombró, o es una versión anterior;
  3. cuando el orden sale de lo que anotó Word, acierta aunque las fechas de los archivos mientan.
"""
import json, os, random, re, subprocess, sys, time, zipfile
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import LINAJE, aislar, borrar, carpeta_temporal

aislar()
segundos = float(sys.argv[1]) if len(sys.argv) > 1 else 20
semilla = int(sys.argv[2]) if len(sys.argv) > 2 else 1
T0 = 1_780_000_000
PALABRAS = "camión señal ñandú corazón árbol pingüino robot rueda motor cable sensor placa tornillo garra brazo torre".split()


def docx(ruta, renglones, cuando, revision):
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
        # Con la hora de verdad, dos copias iguales podrían salir distintas según el segundo en que se arman.
        def poner(nombre, texto):
            z.writestr(zipfile.ZipInfo(nombre, time.gmtime(cuando)[:6]), texto, zipfile.ZIP_DEFLATED)
        poner("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        cuerpo = "".join(f"<w:p><w:r><w:t>{escape(r)}</w:t></w:r></w:p>" for r in renglones)
        poner("word/document.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="w"><w:body>{cuerpo}</w:body></w:document>')
        f = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(cuando))
        poner("docProps/core.xml", '<?xml version="1.0" encoding="UTF-8"?><cp:coreProperties xmlns:cp="c" xmlns:dcterms="d">'
                   f"<cp:revision>{revision}</cp:revision><dcterms:modified>{f}</dcterms:modified></cp:coreProperties>")


total = {"grupos": 0, "archivos": 0, "cuentas": 0, "borrables": 0, "con aviso": 0, "orden de Word": 0}
t = time.time()
while time.time() - t < segundos:
    total["grupos"] += 1
    az = random.Random(semilla * 100003 + total["grupos"])
    raiz = carpeta_temporal("sueltos")
    try:
        num = [0]

        def renglon():
            num[0] += 1
            return " ".join(az.choices(PALABRAS, k=az.randint(3, 8))) + f" {num[0]}"

        # Una sola línea de historia: cada versión sale de la anterior.
        versiones = [[renglon() for _ in range(az.randint(8, 30))]]
        for _ in range(az.randint(1, 4)):
            v = list(versiones[-1])
            for _ in range(az.randint(1, 4)):
                q = az.random()
                if q < .6:
                    v.insert(az.randrange(len(v) + 1), renglon())
                elif q < .8 and len(v) > 5:
                    v.pop(az.randrange(len(v)))
                else:
                    v[az.randrange(len(v))] = renglon()
            versiones.append(v)
        word = az.random() < .5
        archivos = []   # (nombre, qué versión, fecha que se ve)
        for k, v in enumerate(versiones):
            for c in range(az.choice([1, 1, 2])):
                n = f"{az.choice(['informe', 'Informe final', 'informe - copia', 'trabajo'])} {len(archivos)}"
                real = T0 + k * 86400
                visible = real if az.random() < .7 else T0 + 30 * 86400 + az.randint(0, 9999)
                if word:
                    n += ".docx"
                    docx(f"{raiz}/{n}", v, real, k + 1)
                else:
                    n += ".txt"
                    fin = az.choice(["\n", "\r\n"])
                    cod = az.choice(["utf-8", "utf-8", "utf-16", "cp1252"])
                    open(f"{raiz}/{n}", "wb").write((fin.join(v) + fin).encode(cod))
                os.utime(f"{raiz}/{n}", (visible, visible))
                archivos.append((n, k, visible))
        az.shuffle(archivos)
        if len(archivos) < 2:
            continue
        rutas = [f"{raiz}/{a[0]}" for a in archivos]
        r = subprocess.run([LINAJE, "--json", *rutas], capture_output=True)
        assert r.returncode == 0, (total["grupos"], r.stderr)
        de = {a[0]: a for a in archivos}
        for c in json.loads(r.stdout)["copias"]:
            total["archivos"] += 1
            yo = de[c["nombre"]]
            mio = set(versiones[yo[1]])
            caso = (semilla, total["grupos"], c["nombre"], c["titulo"], c["motivos"])
            for m in c["motivos"]:
                otro = [n for n in de if n != c["nombre"] and n in m]
                assert len(otro) == 1, caso
                faltan = len(mio - set(versiones[de[otro[0]][1]]))
                dicho = re.search(r"; (\d+) renglon(?:es)? no est|; (1) renglón no est|; (\d+) lines? (?:is|are) not there", m)
                total["cuentas"] += 1
                assert int((dicho[1] or dicho[2] or dicho[3]) if dicho else 0) == faltan, (faltan, caso)
                if word and re.search("versión vieja|old version", m):
                    total["orden de Word"] += 1
                    assert de[otro[0]][1] > yo[1], caso
                if word and re.search("más nuevo que|newer than", m):
                    assert de[otro[0]][1] < yo[1], caso
            if c["titulo"].startswith(("Podés", "Quedate", "You can", "Keep")):
                total["borrables"] += 1
                quedan = [n for n in de if n != c["nombre"] and n in c["titulo"]]
                assert quedan, caso
                if re.search("versiones viejas|old versions", c["titulo"]):
                    assert any(de[n][1] >= yo[1] for n in quedan) or mio <= set().union(*[versiones[de[n][1]] for n in quedan]), caso
                else:
                    assert mio <= set().union(*[versiones[de[n][1]] for n in quedan]), caso
            elif re.search("arece una versión vieja|ooks like an old version", c["titulo"]):
                total["con aviso"] += 1
    finally:
        borrar(raiz)
print(total)
