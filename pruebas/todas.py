#!/usr/bin/env python3
"""Corre todas las pruebas a la vez, en los dos idiomas.

Uso: python3 pruebas/todas.py [segundos de las pruebas al azar] [semilla]
"""
import importlib.util, os, subprocess, sys

aca = os.path.dirname(os.path.abspath(__file__))
segundos = sys.argv[1] if len(sys.argv) > 1 else "20"
semilla = int(sys.argv[2]) if len(sys.argv) > 2 else 1
tandas = [
    ("casos", "es", []), ("idiomas", "es", []),
    ("azar", "es", [segundos, str(semilla)]), ("azar", "en", [segundos, str(semilla + 1)]),
    ("azar_sueltos", "es", [segundos, str(semilla + 2)]), ("azar_sueltos", "en", [segundos, str(semilla + 3)]),
]
# Las que le contestan al programa desde una terminal necesitan algo que no viene con Python: pip install pyte (y pywinpty en Windows).
hay = lambda modulo: importlib.util.find_spec(modulo) is not None
for nombre, modulos in (("mover", ["winpty"] if os.name == "nt" else []), ("pantalla", ["pyte"] + (["winpty"] if os.name == "nt" else []))):
    faltan = [m for m in modulos if not hay(m)]
    if not faltan:
        tandas.append((nombre, "es", []))
    elif "CI" in os.environ:
        sys.exit(f"para {nombre} falta {faltan}")
    else:
        print(f"== {nombre}: no la corro, falta {', '.join(faltan)}")
corriendo = []
for nombre, idioma, args in tandas:
    p = subprocess.Popen([sys.executable, os.path.join(aca, nombre + ".py"), *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         env=dict(os.environ, IDIOMA=idioma, PYTHONIOENCODING="utf-8", PYTHONUTF8="1"))
    corriendo.append((f"{nombre} ({idioma})", p))
mal = 0
for nombre, p in corriendo:
    salida = p.communicate()[0].decode("utf-8", "replace")
    mal += p.returncode != 0
    print(f"== {nombre}: {'bien' if p.returncode == 0 else 'MAL'}")
    print("\n".join(l for l in salida.splitlines() if not l.startswith("bien ")).strip()[-3000:], "\n", flush=True)
sys.exit(mal > 0)
