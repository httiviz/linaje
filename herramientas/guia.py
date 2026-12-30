#!/usr/bin/env python3
"""Arma "Como funciona Linaje.pdf" a partir de guia/guia.html, con Chromium.

Uso: python3 herramientas/guia.py
"""
import base64, os, subprocess, tempfile
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
h = open("guia/guia.html").read()
letras = "\n".join(
    '@font-face { font-family: "Alegreya Sans"; font-weight: %d; src: url(data:font/woff2;base64,%s) format("woff2"); }'
    % (w, base64.b64encode(open(f"web/alegreya-sans-{w}.woff2", "rb").read()).decode()) for w in (400, 700))
assert h.count("/*LETRAS*/") == 1 and h.count("/*DATOS*/null") == 1
h = h.replace("IMAGEN", "data:image/png;base64," + base64.b64encode(open("imagenes/terminal-es.png", "rb").read()).decode())
h = h.replace("/*LETRAS*/", letras).replace("/*DATOS*/null", open("guia/ejemplos.json").read().replace("<", "\\u003c"))
with tempfile.TemporaryDirectory() as t:
    open(t + "/guia.html", "w").write(h)
    subprocess.run(["chromium", "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={t}/perfil",
                    "--no-pdf-header-footer", "--virtual-time-budget=4000", f"--print-to-pdf={os.getcwd()}/Como funciona Linaje.pdf",
                    "file://" + t + "/guia.html"], check=True, capture_output=True, timeout=60)
print("Como funciona Linaje.pdf")
