#!/usr/bin/env python3
"""Inventa familias de copias con historia conocida y controla lo que dice Linaje sin confiar en él.

Uso: python3 pruebas/azar.py [segundos] [semilla]

Para cada familia comprueba:
  1. si dice que una copia se puede borrar, todo su contenido queda en las copias que nombró;
  2. la lista "quedate con" cubre todo y no hay otra más chica;
  3. cuando está seguro de cuál es más vieja, acierta;
  4. la unión tiene cada contenido de cada copia, y las originales no cambiaron.
"""
import hashlib, itertools, json, os, random, shutil, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import LINAJE, aislar, borrar, carpeta_temporal

aislar()
segundos = float(sys.argv[1]) if len(sys.argv) > 1 else 40
semilla = int(sys.argv[2]) if len(sys.argv) > 2 else 1
T0 = 1_780_000_000
PALABRAS = "agua fuego tierra aire sol luna rio monte casa perro gato mesa silla libro papel tinta".split()
# Git limpia por detrás después de un commit: si la prueba copia la carpeta en ese momento, falla la copia.
ENTORNO = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull, GIT_CONFIG_COUNT="2", GIT_CONFIG_KEY_0="gc.auto",
               GIT_CONFIG_VALUE_0="0", GIT_CONFIG_KEY_1="maintenance.auto", GIT_CONFIG_VALUE_1="false",
               GIT_AUTHOR_NAME="p", GIT_AUTHOR_EMAIL="p@p", GIT_COMMITTER_NAME="p", GIT_COMMITTER_EMAIL="p@p")


def git(d, *a, reloj=None):
    e = dict(ENTORNO)
    if reloj:
        e["GIT_AUTHOR_DATE"] = e["GIT_COMMITTER_DATE"] = f"{reloj} +0000"
    return subprocess.run(["git", "-C", d, *a], env=e, capture_output=True, check=True).stdout


def relativa(p, d):
    return os.path.relpath(p, d).replace("\\", "/")


def contenidos(d):
    r = {}
    for b, ds, fs in os.walk(d):
        ds[:] = [x for x in ds if x != ".git"]
        for f in fs:
            p = os.path.join(b, f)
            datos = open(p, "rb").read()
            if datos:
                r.setdefault(hashlib.sha1(b"blob %d\0" % len(datos) + datos).hexdigest(), []).append(relativa(p, d))
    return r


def en_git(d):
    if not os.path.isdir(d + "/.git"):
        return set(), set()
    commits = set(git(d, "rev-list", "--all").decode().split())
    objetos = [l.split()[0] for l in git(d, "rev-list", "--all", "--objects").decode().splitlines()]
    return set(objetos), commits


def foto(d):
    return sorted((relativa(os.path.join(b, f), d), os.path.getmtime(os.path.join(b, f)),
                   hashlib.sha1(open(os.path.join(b, f), "rb").read()).hexdigest()) for b, _, fs in os.walk(d) for f in fs)


class Mundo:
    def __init__(self, az, raiz):
        self.az, self.raiz, self.reloj, self.n = az, raiz, T0, 0
        self.copias = []      # rutas
        self.origen = {}      # ruta -> (de quién, momento)
        self.estados = {}     # ruta -> [(momento, {archivo: huella})]

    def anotar(self, d):
        self.estados.setdefault(d, []).append((self.reloj, {r: h for r, _, h in foto(d) if ".git/" not in r}))

    def estado(self, d, cuando):
        """Cómo estaba la rama de `d` en ese momento, aunque `d` todavía no se hubiera copiado."""
        while self.estados[d][0][0] > cuando:
            d = self.origen[d][0]
        return [e for t, e in self.estados[d] if t <= cuando][-1]

    def pasado(self, d):
        """Todos los contenidos por los que pasó la rama de `d`, siguiendo de quién se copió."""
        r, hasta = set(), float("inf")
        while True:
            for t, e in self.estados[d]:
                if t <= hasta:
                    r |= set(e.values())
            if d not in self.origen:
                return r
            d, hasta = self.origen[d]

    def pasa(self, a=400, b=90000):
        self.reloj += self.az.randint(a, b)

    def renglon(self):
        self.n += 1
        return " ".join(self.az.choices(PALABRAS, k=4)) + f" {self.n}"

    def escribir(self, p, texto):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", newline="").write(texto)
        os.utime(p, (self.reloj, self.reloj))

    def nueva(self):
        d = os.path.join(self.raiz, "proyecto")
        for i in range(self.az.randint(9, 22)):
            self.pasa(150, 4000)
            self.escribir(f"{d}/{self.az.choice(['', 'src/', 'src/ui/', 'notas/'])}a{i}.txt",
                          "\n".join(self.renglon() for _ in range(self.az.randint(1, 25))) + "\n")
        self.copias.append(d)
        self.anotar(d)
        if self.az.random() < .5:
            git(d, "init", "-q")
            self.commit(d)

    def commit(self, d):
        if os.path.isdir(d + "/.git"):
            git(d, "add", "-A")
            git(d, "commit", "-q", "--allow-empty", "-m", f"paso {self.reloj}", reloj=self.reloj)

    def archivos(self, d):
        return [os.path.join(b, f) for b, ds, fs in os.walk(d) if "/.git" not in b.replace("\\", "/") for f in fs]

    def copiar(self):
        de = self.az.choice(self.copias)
        self.pasa()
        a = os.path.join(self.raiz, f"{self.az.choice(['proyecto copia', 'respaldo', 'proyecto (1)', 'viejo'])} {len(self.copias)}")
        shutil.copytree(de, a, symlinks=True)
        if self.az.random() < .4:                      # cp -r sin conservar fechas
            for p in self.archivos(a):
                os.utime(p, (self.reloj, self.reloj))
        if self.az.random() < .3:
            os.path.isdir(a + "/.git") and borrar(a + "/.git")
        self.copias.append(a)
        self.origen[a] = (de, self.reloj)
        self.anotar(a)

    def tocar(self):
        d = self.az.choice(self.copias)
        self.pasa()
        que = self.az.random()
        fs = self.archivos(d)
        p = self.az.choice(fs)
        if que < .5:
            r = open(p, newline="").read().split("\n")
            if self.az.random() < .3 and len(r) > 3:
                r.pop(self.az.randrange(len(r) - 1))
            r.insert(self.az.randrange(len(r)), self.renglon())
            self.escribir(p, "\n".join(r))
        elif que < .75:
            self.escribir(f"{d}/{self.az.choice(['', 'src/', 'otros/'])}n{self.reloj}.txt", self.renglon() + "\n")
        elif que < .85 and len(fs) > 6:
            os.remove(p)
        elif que < .93:
            os.rename(p, p + ".movido")
        else:
            datos = open(p, "rb").read().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            if datos == open(p, "rb").read():
                return
            open(p, "wb").write(datos)
            os.utime(p, (self.reloj, self.reloj))
        self.anotar(d)
        if self.az.random() < .3:
            self.commit(d)


def revisar(m, num):
    d = json.loads(subprocess.run([LINAJE, "--json", *m.copias], capture_output=True, check=True).stdout)
    cont = [contenidos(c) for c in m.copias]
    gits = [en_git(c) for c in m.copias]
    formas = [{b"\n".join(x.rstrip() for x in open(os.path.join(c, p[0]), "rb").read().splitlines()).rstrip(): 1
               for p in k.values()} for c, k in zip(m.copias, cont)]
    n = len(m.copias)
    cuenta = {"borrables": 0, "seguras": 0, "dudas": 0}

    def cubre(k, x, con_formas):
        """¿Todo lo de x está en las copias k?"""
        for h, ps in cont[x].items():
            if any(h in cont[y] or h in gits[y][0] for y in k):
                continue
            t = b"\n".join(l.rstrip() for l in open(os.path.join(m.copias[x], ps[0]), "rb").read().splitlines()).rstrip()
            if con_formas and any(t in formas[y] for y in k):
                continue
            return False
        return all(any(c in gits[y][1] for y in k) for c in gits[x][1])

    for x, c in enumerate(d["copias"]):
        assert x not in c["bastan"]
        if c["nivel"] == "libre":
            cuenta["borrables"] += 1
            assert cubre(c["bastan"], x, False), f"{num}: dice que {c['nombre']} sobra y se perdería algo"
        else:
            assert not cubre([y for y in range(n) if y != x], x, False), f"{num}: {c['nombre']} sobra y no lo dijo"
        if c["nivel"] == "viejas":
            # Lo que llama versión vieja, ¿pasó alguna vez por la rama de otra copia? Si no, es trabajo propio de esta.
            otras = set()
            for y in range(n):
                if y != x:
                    otras |= m.pasado(m.copias[y])
            hoy = m.estados[m.copias[x]][-1][1]
            perdidos = [r["ruta"] for r in c["riesgos"] if r["ruta"] in hoy and hoy[r["ruta"]] not in otras and not any(x in r["nota"] for x in ("solo cambian", "todo lo que dice", "only spaces", "everything it says"))]
            avisa = c["titulo"].startswith(("Parece", "Looks"))
            k = "viejas con aviso" if avisa else "viejas"
            cuenta[k] = cuenta.get(k, 0) + 1
            if perdidos and avisa:
                cuenta["avisó bien"] = cuenta.get("avisó bien", 0) + 1
            elif perdidos:
                cuenta["propias"] = cuenta.get("propias", 0) + 1
                cuenta.setdefault("casos_p", []).append((num, c["nombre"], perdidos[0]))
    k = d["quedarse"]
    assert all(cubre(k, x, False) for x in range(n)), f"{num}: el plan pierde algo"
    for t in range(1, len(k)):
        for otro in itertools.combinations(range(n), t):
            assert not all(cubre(otro, x, False) for x in range(n)), f"{num}: había un plan más chico: {otro} en vez de {k}"

    # Orden: ¿una copia cuelga de otra que en verdad es posterior?
    rama = {x: r for r, v in enumerate(d["ramas"]) for x in v["copias"]}
    for x in range(n):
        v = d["ramas"][rama[x]]
        if v["padre"] < 0 or not d["ramas"][v["padre"]]["copias"]:
            cuenta["dudas"] += 1
            continue
        y = d["ramas"][v["padre"]]["copias"][0]
        # La verdad: y es un estado anterior de x si y no cambió nada después de que se separaron.
        # Mover un archivo no cuenta, ni llegar los dos por su lado al mismo contenido.
        corte = separacion(m, m.copias[x], m.copias[y])
        antes_y = m.estado(m.copias[y], corte)
        hoy_x, hoy_y = m.estados[m.copias[x]][-1][1], m.estados[m.copias[y]][-1][1]
        propios = set(hoy_y.values()) - set(antes_y.values()) - set(hoy_x.values())
        propios |= {h for r, h in antes_y.items() if hoy_x.get(r) == h and h not in hoy_y.values()}
        if v["seguro"]:
            cuenta["seguras"] += 1
            if propios:
                cuenta["mal"] = cuenta.get("mal", 0) + 1
                cuenta.setdefault("casos", []).append((num, d["copias"][y]["nombre"], "->", d["copias"][x]["nombre"]))

    antes = [foto(c) for c in m.copias]
    dest = os.path.join(m.raiz, "unida")
    extra = ["--mezclar"] if m.az.random() < .5 else []
    r = subprocess.run([LINAJE, "unir", *m.copias, "--en", dest, *extra], capture_output=True, text=True)
    assert r.returncode == 0, f"{num}: la unión falló: {r.stdout}{r.stderr}"
    todo = contenidos(dest)
    for x in range(n):
        assert set(cont[x]) <= set(todo), f"{num}: la unión perdió algo de {m.copias[x]}"
        assert foto(m.copias[x]) == antes[x], f"{num}: la unión cambió una original"
    commits = set()
    for b, ds, fs in os.walk(dest):
        for g in [x for x in ds if x in (".git", "historial.git", "history.git")]:
            commits |= set(subprocess.run(["git", "--git-dir", os.path.join(b, g), "rev-list", "--all"], env=ENTORNO,
                                          capture_output=True, check=True).stdout.decode().split())
    assert set().union(*(g[1] for g in gits)) <= commits, f"{num}: la unión perdió commits"
    return cuenta


def separacion(m, a, b):
    """Momento en que dos copias dejaron de ser la misma, siguiendo de quién salió cada una."""
    def linea(x):
        r = [(x, float("inf"))]
        while x in m.origen:
            x, t = m.origen[x]
            r.append((x, t))
        return r
    lb = dict(linea(b))
    tope = float("inf")
    for x, t in linea(a):
        tope = min(tope, t)
        if x in lb:
            camino = [q for y, q in linea(b)]
            hasta_b = min(q for y, q in linea(b)[: [y for y, _ in linea(b)].index(x) + 1])
            return min(tope, hasta_b)
    return 0


total, fam, t = {}, 0, time.time()
while time.time() - t < segundos:
    fam += 1
    az = random.Random(semilla * 100003 + fam)
    raiz = carpeta_temporal("azar")
    try:
        m = Mundo(az, raiz)
        m.nueva()
        for _ in range(az.randint(1, 4)):
            for _ in range(az.randint(0, 5)):
                m.tocar()
            m.copiar()
        for _ in range(az.randint(0, 7)):
            m.tocar()
        for k, v in revisar(m, fam).items():
            total[k] = total.get(k, 0 if isinstance(v, int) else []) + v
    finally:
        borrar(raiz)
print(f"{fam} familias, semilla {semilla}: {total}")
