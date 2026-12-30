"""Lo que comparten las pruebas: dónde está el programa, con qué entorno se corre y una terminal de mentira para contestarle."""
import os, re, shutil, stat, sys, tempfile, time

WINDOWS, MAC = os.name == "nt", sys.platform == "darwin"
LINAJE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "linaje.exe" if WINDOWS else "linaje")
IDIOMAS = {"es": "es_PY.UTF-8", "en": "en_US.UTF-8"}
# Los códigos con que la terminal mueve el cursor y cambia de color.
CODIGOS = re.compile(r"\x1b\[[0-9;?<>=]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[()][0-9A-B]|\x1b[=>78cDEHM]")


def entorno(casa, idioma="es", **variables):
    """Las variables de esta computadora, pero con otra carpeta personal: lo que Linaje anote o tire queda ahí."""
    # Tampoco pasa cuál es la terminal de verdad: el programa le hablaría a esa y no a la de la prueba.
    ajenas = ("XDG_", "LC_", "TERM_", "KITTY_", "GHOSTTY_", "WEZTERM_", "ALACRITTY_", "KONSOLE_", "VTE_", "ZELLIJ", "TMUX", "WT_")
    e = {k: v for k, v in os.environ.items() if not k.startswith(ajenas) and k not in ("LANG", "OneDrive", "IDIOMA", "STY", "COLORTERM")}
    e.update(HOME=casa, TERM="xterm-256color", LANG=IDIOMAS.get(idioma, idioma))
    if WINDOWS:
        e.update(USERPROFILE=casa, LOCALAPPDATA=os.path.join(casa, "AppData", "Local"))
    e.update(variables)
    return e


def aislar():
    """Corre lo que sigue como alguien que recién llega, en el idioma que pide IDIOMA: sin la configuración de quien prueba."""
    e = entorno(os.path.join(tempfile.gettempdir(), "linaje-pruebas-sin-casa"), os.environ.get("IDIOMA", "es"))
    os.environ.clear()
    os.environ.update(e)


def borrar(carpeta):
    """Windows no borra lo que es de solo lectura, como los archivos que guarda git."""
    def soltar(hacer, ruta, _):
        os.chmod(ruta, stat.S_IWRITE)
        hacer(ruta)
    shutil.rmtree(carpeta, onerror=soltar)


def carpeta_temporal(nombre):
    """La ruta completa y sin atajos: en Mac /var es un enlace, y en Windows puede venir abreviada (RUNNER~1)."""
    return os.path.realpath(tempfile.mkdtemp(prefix=f"linaje-{nombre}-"))


class Terminal:
    """Corre un programa adentro de una terminal: un pty en Linux y Mac, la consola de Windows con pywinpty."""

    def __init__(self, args, entorno, carpeta, filas=40, columnas=220):
        self.todo, self.visto, self.abierta = "", 0, True
        if WINDOWS:
            from winpty import PtyProcess
            self.p = PtyProcess.spawn(args, cwd=carpeta, env=entorno, dimensions=(filas, columnas))
            import threading
            threading.Thread(target=self._juntar, daemon=True).start()
        else:
            import fcntl, pty, struct, termios
            self.pid, self.fd = pty.fork()
            if self.pid == 0:
                fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", filas, columnas, 0, 0))
                os.chdir(carpeta)
                os.execvpe(args[0], args, entorno)

    def _juntar(self):
        while True:
            try:
                self.todo += self.p.read(65536)
            except (EOFError, OSError):
                self.abierta = False
                return

    def leer(self, espera=0.1):
        """Junta lo que haya llegado."""
        if WINDOWS:
            time.sleep(espera)
            return
        import select
        while self.abierta and select.select([self.fd], [], [], espera)[0]:
            try:
                d = os.read(self.fd, 65536)
            except OSError:
                d = b""
            if not d:
                self.abierta = False
                return
            self.todo += d.decode("utf-8", "replace")
            espera = 0

    def texto(self):
        return CODIGOS.sub("", self.todo).replace("\r\n", "\n")

    def esperar(self, patron, segundos=60):
        """Hasta que aparezca algo nuevo que cumpla con el patrón. `False` si se cerró o no apareció."""
        limite = time.time() + segundos
        while True:
            m = re.compile(patron).search(self.texto(), self.visto)
            if m:
                self.visto = m.end()
                return True
            if not self.abierta or time.time() > limite:
                return False
            self.leer()

    def escribir(self, s):
        self.p.write(s) if WINDOWS else os.write(self.fd, s.encode())

    def terminar(self, segundos=30):
        """Espera a que se cierre y devuelve su código. `None` si hubo que cortarlo."""
        limite = time.time() + segundos
        while self.abierta and time.time() < limite:
            self.leer()
            if WINDOWS and not self.p.isalive():
                time.sleep(0.3)
                break
        if WINDOWS:
            if self.p.isalive():
                self.p.terminate(force=True)
                return None
            return self.p.exitstatus
        if self.abierta:
            os.kill(self.pid, 9)
        os.close(self.fd)
        estado = os.waitpid(self.pid, 0)[1]
        return None if self.abierta else os.waitstatus_to_exitcode(estado)
