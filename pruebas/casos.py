#!/usr/bin/env python3
"""Casos que alguna vez salieron mal. Cada uno arma archivos de mentira, corre Linaje y mira qué contesta.

Uso: python3 pruebas/casos.py
"""
import json, os, shutil, subprocess, sys, time, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import LINAJE, aislar, borrar, carpeta_temporal

aislar()
# Git limpia por detrás después de un commit: si la prueba copia la carpeta en ese momento, falla la copia.
ENTORNO = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull, GIT_CONFIG_COUNT="2", GIT_CONFIG_KEY_0="gc.auto",
               GIT_CONFIG_VALUE_0="0", GIT_CONFIG_KEY_1="maintenance.auto", GIT_CONFIG_VALUE_1="false", GIT_AUTHOR_NAME="p",
               GIT_AUTHOR_EMAIL="p@p", GIT_COMMITTER_NAME="p", GIT_COMMITTER_EMAIL="p@p")
T0 = 1_780_000_000
raiz = carpeta_temporal("casos")
fallas = 0


def git(d, *a):
    return subprocess.run(["git", "-C", d, *a], env=ENTORNO, capture_output=True, check=True).stdout.decode().strip()


def poner(ruta, datos, hora=T0):
    ruta = os.path.join(raiz, ruta)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    open(ruta, "wb").write(datos if isinstance(datos, bytes) else datos.encode())
    os.utime(ruta, (hora, hora))


def base(d, con_git=True):
    for i in range(10):
        poner(f"{d}/a{i}.txt", f"archivo {i}\nrenglón común {i}\n", T0 + i * 1000)
    if con_git:
        git(f"{raiz}/{d}", "init", "-q")
        git(f"{raiz}/{d}", "add", "-A")
        git(f"{raiz}/{d}", "commit", "-qm", "uno")


def copiar(a, b):
    shutil.copytree(f"{raiz}/{a}", f"{raiz}/{b}", symlinks=True)


def ver(*nombres):
    r = subprocess.run([LINAJE, "--json", *[f"{raiz}/{n}" for n in nombres]], capture_output=True)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)["copias"]


def revisar(que, bien, visto=""):
    global fallas
    print(("bien  " if bien else "MAL   ") + que + ("" if bien else f": {visto}"))
    fallas += not bien


def xlsx(ruta, valor="7", formula="A1+5", imagen=b"imagen", texto="Total"):
    with zipfile.ZipFile(os.path.join(raiz, ruta), "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        z.writestr("xl/workbook.xml", '<?xml version="1.0"?><workbook><sheets><sheet name="Hoja1" sheetId="1"/></sheets></workbook>')
        z.writestr("xl/sharedStrings.xml", f'<?xml version="1.0"?><sst><si><t>{texto}</t></si></sst>')
        z.writestr("xl/worksheets/sheet1.xml", '<?xml version="1.0"?><worksheet><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c>'
                   f'<c r="B1"><f>{formula}</f><v>{valor}</v></c></row></sheetData></worksheet>')
        z.writestr("xl/media/image1.png", imagen)
    os.utime(os.path.join(raiz, ruta), (T0, T0))


try:
    # Tres cosas de git que no se ven mirando las ramas.
    base("s")
    copiar("s", "s2")
    for i in range(3):
        poner("s/a1.txt", f"idea guardada {i}\n")
        git(f"{raiz}/s", "stash")
    c = ver("s", "s2")[0]
    revisar("los guardados viejos de git stash cuentan como trabajo", c["nivel"] == "unica" and len(c["commits"]) >= 3, c)

    base("w")
    copiar("w", "w2")
    git(f"{raiz}/w", "worktree", "add", "-q", "--detach", f"{raiz}/otra")
    poner("otra/a2.txt", "trabajo en la otra carpeta\n")
    git(f"{raiz}/otra", "commit", "-qam", "suelto")
    c = ver("w", "w2")[0]
    revisar("un commit de otra carpeta de trabajo cuenta", c["nivel"] == "unica", c)

    base("d", False)
    poner("d/dist/hecho_a_mano.js", "uno\n")
    git(f"{raiz}/d", "init", "-q")
    git(f"{raiz}/d", "add", "-Af")
    git(f"{raiz}/d", "commit", "-qm", "uno")
    copiar("d", "d2")
    poner("d2/dist/hecho_a_mano.js", "uno\ndos, a mano\n", T0 + 90000)
    c = ver("d", "d2")[1]
    revisar("una carpeta dist guardada en git no es descartable", c["nivel"] == "unica", c)

    # Una carpeta con las fechas pisadas no puede hacer pasar por viejo un cambio ajeno.
    base("p", False)
    copiar("p", "p2")
    poner("p2/a3.txt", "archivo 3\nrenglón común 3\nagregado por mí\n", T0 + 500_000)
    copiar("p", "p3")
    for i in range(10):
        os.utime(f"{raiz}/p3/a{i}.txt", (T0 + 900_000 + i, T0 + 900_000 + i))
    c = ver("p", "p2", "p3")[1]
    revisar("un cambio propio no es una versión vieja de una copia más reciente", c["nivel"] == "unica", c)

    # Las dos editaron el mismo archivo después de separarse.
    base("q", False)
    copiar("q", "q2")
    poner("q2/a1.txt", "archivo 1\nrenglón común 1\nlo de q2\n", T0 + 200_000)
    poner("q/a0.txt", "archivo 0\nrenglón común 0\notra cosa de q\n", T0 + 100_000)
    poner("q/a1.txt", "archivo 1\nrenglón común 1\nlo de q\n", T0 + 300_000)
    c = ver("q", "q2")[1]
    revisar("si las dos cambiaron por su lado, no se ofrece borrar la más vieja", c["nivel"] == "unica", c)

    # Un contenido que en una copia está también adentro de dist se mira igual.
    base("g", False)
    copiar("g", "g2")
    poner("g/public/m.txt", "uno\ndos\ntres\n", T0 + 50_000)
    poner("g/dist/m.txt", "uno\ndos\ntres\n", T0 + 60_000)
    poner("g2/public/m.txt", "uno\ndos\n", T0 + 40_000)
    c = ver("g", "g2")[0]
    r = [x["nota"] for x in c["riesgos"] if x["ruta"] == "public/m.txt"]
    revisar("cuenta los renglones aunque haya otra igual en dist", r and "1 renglón" in r[0], r)

    # Archivos sueltos.
    texto = "El ñandú cruzó el camino\nCamión, corazón y pingüino\nFin\n"
    poner("u8.txt", texto)
    poner("u16.txt", texto.encode("utf-16"))
    poner("w1252.txt", texto.encode("cp1252"))
    for n in ("u16.txt", "w1252.txt"):
        c = ver("u8.txt", n)[1]
        revisar(f"el mismo texto guardado de otra forma ({n})", c["nivel"] == "viejas" and "acentos" in str(c["motivos"]), c)
    poner("u16b.txt", (texto + "Una línea más\n").encode("utf-16"), T0 + 9000)
    c = ver("u8.txt", "u16b.txt")[1]
    revisar("y encuentra lo que se agregó", "1 renglón no está allá" in str(c["motivos"]), c)

    xlsx("a.xlsx")
    xlsx("formula.xlsx", formula="A1+6")
    xlsx("imagen.xlsx", imagen=b"otra")
    c = ver("a.xlsx", "formula.xlsx")[1]
    revisar("una fórmula distinta con el mismo resultado se nota", "1 renglón no está" in str(c["motivos"]), c)
    c = ver("a.xlsx", "imagen.xlsx")[1]
    revisar("una imagen cambiada adentro de una planilla se nota", c["nivel"] == "unica" and "imágenes" in str(c["motivos"]), c)

    # Lo de solo lectura, como todo lo que guarda git, también llega a la unión con su fecha.
    for x in ("p1", "p2"):
        for n in range(4):
            poner(f"{x}/{n}.txt", f"renglón {n} de {x if n == 3 else 'las dos'}\n" * 9)
        os.utime(f"{raiz}/{x}/3.txt", (1_700_000_000, 1_700_000_000))
        os.chmod(f"{raiz}/{x}/3.txt", 0o444)
    r = subprocess.run([LINAJE, "unir", "p1", "p2", "--en", "punidas"], cwd=raiz, capture_output=True, text=True, encoding="utf8")
    hay = {os.path.relpath(os.path.join(b, f), raiz + "/punidas").replace("\\", "/"): os.path.getmtime(os.path.join(b, f)) for b, _, fs in os.walk(raiz + "/punidas") for f in fs}
    revisar("los de solo lectura llegan a la unión", r.returncode == 0 and sum(v == 1_700_000_000 for v in hay.values()) == 2, (r.stdout, r.stderr, hay))

    # La carpeta nueva, el informe y la principal, con la ruta entera y escrita como la escribe cada sistema.
    lejos = os.path.join(raiz, "junta de los dos")
    r = subprocess.run([LINAJE, "unir", os.path.join(raiz, "p1"), os.path.join(raiz, "p2"), "--en", lejos, "--principal", os.path.join(raiz, "p1")], capture_output=True, text=True, encoding="utf8")
    revisar("unir en una ruta completa", r.returncode == 0 and os.path.exists(lejos + "/0.txt"), (r.stdout, r.stderr))
    r = subprocess.run([LINAJE, "p1", "p2", "--html", os.path.join(raiz, "informe.html")], cwd=raiz, capture_output=True, text=True, encoding="utf8")
    revisar("informe en una ruta completa", r.returncode == 0 and os.path.getsize(raiz + "/informe.html") > 50_000, (r.stdout, r.stderr))
    r = subprocess.run([LINAJE, "unir", "p1", "p2", "--en", os.path.join(raiz, "no", "existe")], cwd=raiz, capture_output=True, text=True, encoding="utf8")
    revisar("unir donde no se puede lo dice", r.returncode == 2 and "No existe la carpeta" in r.stderr, (r.stdout, r.stderr))

    # Archivos armados para ocupar toda la memoria al abrirlos: de pocos KB, gigantes por dentro.
    relleno = b"<w:p><w:r><w:t>" + b"a" * (1 << 20) + b"</w:t></w:r></w:p>"
    for n in ("bomba.docx", "bomba2.docx"):
        with zipfile.ZipFile(os.path.join(raiz, n), "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", "<Types/>")
            for k in range(8):
                z.writestr(f"word/header{k}.xml", b"<w:hdr>" + relleno * 40 + n.encode() + b"</w:hdr>")
    for n in ("tabla.xlsx", "tabla2.xlsx"):
        with zipfile.ZipFile(os.path.join(raiz, n), "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", "<Types/>")
            z.writestr("xl/sharedStrings.xml", "<sst><si><t>" + "a" * 3_000_000 + n + "</t></si></sst>")
            z.writestr("xl/worksheets/sheet1.xml", "<worksheet><sheetData>" + '<row><c t="s"><v>0</v></c></row>' * 200_000 + "</sheetData></worksheet>")
    # Con la misma fecha: si no, la más vieja se avisa como "parece una versión vieja, abrilo antes de borrarlo".
    for n in ("bomba.docx", "bomba2.docx", "tabla.xlsx", "tabla2.xlsx"):
        os.utime(os.path.join(raiz, n), (T0, T0))
    t = time.time()
    c = ver("bomba.docx", "bomba2.docx") + ver("tabla.xlsx", "tabla2.xlsx")
    revisar("un archivo trampa no la cuelga ni se ofrece borrar", time.time() - t < 20 and all(x["nivel"] == "unica" for x in c), c)

    # Fotos: hace falta Pillow para inventarlas.
    try:
        from PIL import Image
    except ImportError:
        print("      (sin Pillow no se prueban las fotos)")
    else:
        import random
        az = random.Random(1)
        chica = Image.new("RGB", (170, 200))
        chica.putdata([tuple(az.randrange(256) for _ in range(3)) for _ in range(170 * 200)])
        # Medidas que no son múltiplo de 8, que es como se achican los JPEG al abrirlos.
        im = chica.resize((1346, 1601), Image.BICUBIC)
        im.save(f"{raiz}/f.jpg", quality=92)
        im.save(f"{raiz}/f.png")
        im.resize((673, 800), Image.LANCZOS).save(f"{raiz}/f_chica.jpg", quality=80)
        im.crop((14, 16, 1346, 1601)).resize((1346, 1601), Image.LANCZOS).save(f"{raiz}/f_movida.jpg", quality=92)
        for n, misma in (("f.png", True), ("f_chica.jpg", True), ("f_movida.jpg", False)):
            r = json.loads(subprocess.run([LINAJE, "--json", f"{raiz}/f.jpg", f"{raiz}/{n}"], capture_output=True).stdout)
            revisar(f"{n}: {'es la misma foto' if misma else 'es otra toma'}", (not r["ajenas"]) == misma, r["ajenas"])
finally:
    borrar(raiz)
print("todo bien" if not fallas else f"{fallas} mal")
sys.exit(bool(fallas))
