"""Las imágenes de la documentación, con un equipo inventado. Uso, desde la raíz:  python docs/fuentes/capturas.py"""
from __future__ import annotations

import contextlib
import io
import re
import subprocess
import sys
import tempfile
import threading
import time
from html import escape
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from typing import Any

RAIZ = Path(__file__).parents[2]
sys.path.insert(0, str(RAIZ))
from deadwire import __main__ as programa
from deadwire import consola as consola_
from deadwire import motor, textos
from deadwire.terminal import Pantalla
from deadwire.ventana import Ventana

NAVEGADOR = next(p for p in (Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"), Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")) if p.exists())
AHORA, DIA = time.time(), 86400


def prog(nombre: str, gb: float, quien: str = "") -> dict[str, Any]:
    return {"nombre": nombre, "carpeta": "C:\\Program Files\\" + nombre, "quien": quien, "bytes": int(gb * 1024**3)}


LIBRES = [prog(*x) for x in (("Reino Perdido", 48.2), ("Estudio Render 4", 6.1), ("Simulador Austral", 3.4), ("Conversor Prisma", 0.9), ("Mapa Sur", 0.6), ("Grabador Alba", 0.31), ("Lector Cobre", 0.12))]
PALABRAS = ["Aurora", "Bruma", "Cauce", "Delta", "Estepa", "Faro", "Galia", "Hiedra", "Isla", "Jade", "Kilo", "Loma", "Marea", "Norte", "Oliva", "Prado"]
USADOS = [prog(f"{a} {b}", ((i * 7919) % 97 / 97) ** 4 * 14 + 0.02) for i, (a, b) in enumerate((a, b) for b in ("Studio", "Player", "Tools", "Notes", "Cloud", "Viewer") for a in PALABRAS)]
USADOS += [prog(*x) for x in (("Editor Boreal", 2.8), ("Correo Faro", 1.1), ("Nimbus Sync", 0.4), ("Terminal Roca", 0.2), ("Brisa Chat", 0.5), ("Pixel Brisa", 1.6))]
FIJOS = [prog("Base Boreal SQL", 5.2, "Boreal"), prog("Copias Norte", 0.7), prog("Vortex Audio Driver", 0.3), prog("Brisa Runtime 8", 0.2)]


def adentro(nombre: str, archivo: str = "app.exe") -> str:
    return rf"C:\Program Files\{nombre}\{archivo}"


def servicio(nombre: str, programa_: str, pid: int) -> dict[str, Any]:
    return {"id": nombre, "nombre": nombre, "que": "", "ruta": adentro(programa_), "pid": pid, "anda": True, "solo": True, "dependen": []}


def proceso(nombre: str, programa_: str, pid: int) -> dict[str, Any]:
    return {"pid": pid, "padre": 0, "nombre": nombre, "ruta": adentro(programa_), "orden": ""}


CONTEXTO = {"programas": LIBRES + USADOS + FIJOS, "servicios": [servicio("Boreal SQL", "Base Boreal SQL", 40), servicio("Copias Norte Agent", "Copias Norte", 41), servicio("Nimbus Sync", "Nimbus Sync", 42)],
            "procesos": [proceso("borealsql.exe", "Base Boreal SQL", 40), proceso("copias.exe", "Copias Norte", 41), proceso("nimbus.exe", "Nimbus Sync", 42), proceso("correofaro.exe", "Correo Faro", 43)],
            "tareas": [{"nombre": "Boreal - Backup nocturno", "ruta": adentro("Base Boreal SQL", "backup.exe")}], "arranque": [{"nombre": "Brisa Chat", "ruta": adentro("Brisa Chat")}], "accesos": [], "compartidas": [], "roles": [],
            "conexiones": [{"puerto": p, "local": "10.0.0.10", "remoto": "0.0.0.0", "escucha": True, "pid": i} for p, i in ((1433, 40), (9392, 41))]
            + [{"puerto": p, "local": "10.0.0.10", "remoto": f"10.0.0.{n}", "escucha": False, "pid": i} for p, i, n in ((1433, 40, 21), (1433, 40, 22), (1433, 40, 35), (9392, 41, 60))],
            "path": [{"nombre": "PATH", "ruta": adentro("Terminal Roca", "bin")}, {"nombre": "PATH", "ruta": adentro("Base Boreal SQL", "bin")}],
            "usos": [{"ruta": adentro(n), "cuando": AHORA - d * DIA} for n, d in (("Editor Boreal", 3), ("Pixel Brisa", 21), ("Estudio Render 4", 214), ("Reino Perdido", 148), ("Mapa Sur", 305))] + [{"ruta": adentro(p["nombre"]), "cuando": AHORA - 9 * DIA} for i, p in enumerate(USADOS[:96]) if i % 6]}
CONTEXTO["servicios"] += [servicio(p["nombre"], p["nombre"], 100 + i) for i, p in enumerate(USADOS[:96]) if i % 4 == 1]
CONTEXTO["conexiones"] += [{"puerto": 8000 + i, "local": "10.0.0.10", "remoto": "10.0.0.30", "escucha": False, "pid": 100 + i} for i in range(1, 96, 4)]
SISTEMA = SimpleNamespace(contexto=lambda: CONTEXTO, programas=lambda: CONTEXTO["programas"], limitado=lambda: False, elegir=None, desinstalador=None)
programa.sistema = SISTEMA  # type: ignore[assignment]
motor.os.path.isdir = lambda _: True          # las carpetas inventadas «existen»

PAQUETES = {"libreoffice-fondos": (180, [], set()), "mapas-sur": (96, [], {"/usr/share/mapas/sur.dat"}), "juego-austral": (41, [], {"/usr/share/games/austral.pak"}), "htop": (1, [], {"/usr/bin/htop"}), "nginx": (2, ["tienda-web"], {"/usr/sbin/nginx", "/usr/lib/systemd/system/nginx.service"}),
            "postgresql": (64, [], {"/usr/lib/systemd/system/postgresql.service"}), "openssl": (3, ["curl", "nginx", "openssh-server"], {"/usr/bin/openssl"})}


def consola(idioma: str) -> None:
    programa.WINDOWS = False
    ssh = [{"id": n, "nombre": n, "que": "", "ruta": "", "pid": i, "anda": True, "solo": True, "dependen": []} for i, n in enumerate(("nginx", "postgresql"), 50)]
    k = CONTEXTO | {"servicios": ssh, "procesos": [{"pid": 1, "padre": 0, "nombre": "systemd", "ruta": "", "orden": ""}], "programas": [{"nombre": n, "carpeta": "", "quien": ""} for n in PAQUETES], "conexiones": [
        {"puerto": 5432, "local": "10.0.0.10", "remoto": "0.0.0.0", "escucha": True, "pid": 51}, {"puerto": 5432, "local": "10.0.0.10", "remoto": "10.0.0.21", "escucha": False, "pid": 51}, {"puerto": 5432, "local": "10.0.0.10", "remoto": "10.0.0.22", "escucha": False, "pid": 51}]}
    programa.sistema = SimpleNamespace(contexto=lambda: k, limitado=lambda: False, arrastra=lambda p: (PAQUETES[p][1], False, True), archivos_de=lambda p: PAQUETES[p][2],  # type: ignore[assignment]
                                       tablero=lambda: (lambda p: (PAQUETES[p][1], False, True), lambda p: PAQUETES[p][2], {p: x[0] * 1024**2 for p, x in PAQUETES.items()}))
    e = programa.Equipo(textos.TEXTOS[idioma])
    programa.mostrar_tablero(e)
    print(f"\x1b[38;2;153;153;153mana@srv-web:~$\x1b[0m deadwire {'--programa' if idioma == 'es' else '--program'} postgresql")
    programa.mostrar_veredicto(e.borrar("programa", "postgresql"), e.t["ui"])
    programa.WINDOWS, programa.sistema = True, SISTEMA  # type: ignore[assignment]



def foto(url: str, salida: str, ancho: int, alto: int, escala: float = 1.5) -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as perfil:
        subprocess.run([str(NAVEGADOR), "--headless=new", f"--user-data-dir={perfil}", "--disable-gpu", "--hide-scrollbars", "--force-prefers-reduced-motion", f"--force-device-scale-factor={escala}", f"--window-size={ancho},{alto}",
                        "--virtual-time-budget=6000", f"--screenshot={RAIZ / 'docs/capturas' / salida}", url], capture_output=True, timeout=60, check=True)


def ventana(idioma: str, salida: str, alto: int, guion: str, ancho: int = 1280, escala: float = 1.5) -> None:
    """La página de verdad, servida como siempre, con un guion que toca los botones."""
    v = Ventana(programa.Equipo(textos.TEXTOS[idioma]), idioma, SISTEMA)
    pagina = v.pagina
    v.pagina = lambda: pagina().replace("<style>", f"<script>Object.defineProperty(document.documentElement,'clientWidth',{{value:{ancho}}})</script><style>").replace("</body>", f"<script>addEventListener('load',()=>setTimeout(async()=>{{{guion}}},900))</script></body>")  # type: ignore[method-assign]
    s = ThreadingHTTPServer(("127.0.0.1", 0), v._pedidos())
    threading.Thread(target=s.serve_forever, daemon=True).start()
    # la página se arma unos píxeles más angosta que la imagen: se le dice el ancho final
    foto(f"http://127.0.0.1:{s.server_address[1]}/{v.clave}/", salida, ancho, alto, escala)
    s.shutdown()


def terminal(orden: str, hacer: Any, salida: str, fondo: str, alto: int) -> None:
    """Lo que imprime la consola, con sus colores."""
    texto = io.StringIO()
    texto.isatty = lambda: True  # type: ignore[method-assign]
    with contextlib.redirect_stdout(texto):
        hacer()
    html = texto.getvalue().replace("&", "&amp;").replace("<", "&lt;")
    html = re.sub(r"\x1b\[1;38;2;(\d+);(\d+);(\d+)m", r'<b style="color:rgb(\1,\2,\3)">', html)
    html = re.sub(r"\x1b\[38;2;(\d+);(\d+);(\d+)m", r'<b style="font-weight:400;color:rgb(\1,\2,\3)">', html).replace("\x1b[1m", "<b>").replace("\x1b[0m", "</b>")
    with tempfile.TemporaryDirectory() as d:
        a = Path(d) / "t.html"
        a.write_text(f'<meta charset="utf-8"><body style="margin:0;padding:26px 32px;background:{fondo};color:#eee;font:16px/1.5 Cascadia Mono,Consolas,monospace"><pre style="margin:0;font:inherit;white-space:pre-wrap"><span style="color:#999">ana@srv-web:~$</span> {orden}\n{html}</pre>', encoding="utf-8")
        foto(a.as_uri(), salida, 1070, alto, 2)


def pantalla(hacer: Any, salida: str) -> None:
    """La consola a pantalla completa, letra por letra."""
    p = Pantalla(consola_.FONDO, (120, 36))
    hacer(p)
    html = [f'<meta charset="utf-8"><body style="margin:0;background:rgb{p.fondo}"><pre style="margin:0;font:16px/20px Cascadia Mono,Consolas,monospace">']
    for fila in p.celdas:
        for letra, frente, fondo, fuerte in fila:
            medio = letra == "▀"
            estilo = f"background:linear-gradient(rgb{frente} 50%,rgb{fondo} 50%)" if medio else f"background:rgb{fondo};color:rgb{frente};font-weight:{700 if fuerte else 400}"
            html.append(f'<span style="display:inline-block;width:10px;height:20px;vertical-align:top;overflow:hidden;{estilo}">{"" if medio else escape(letra)}</span>')
        html.append("\n")
    with tempfile.TemporaryDirectory() as d:
        a = Path(d) / "c.html"
        a.write_text("".join(html), encoding="utf-8")
        foto(a.as_uri(), salida, 1200, 720, 2)


def ciudad(idioma: str, p: Pantalla) -> None:
    consola_.platform = SimpleNamespace(node=lambda: "PC-ANA")  # type: ignore[assignment]
    c = consola_.Consola(programa.Equipo(textos.TEXTOS[idioma]), None)
    c.tarea.hilo.join()  # type: ignore[union-attr]
    c.avanzar()
    for _ in range(40):          # hasta que la cámara llega al edificio
        c.dibujar(p, 3.0)


# La portada es la ciudad de verdad, sin el buscador y con el título más grande.
PORTADA = "for(const x of document.querySelectorAll('.baj,.tipos,.caja,.len,.filtros,.tab,.fin'))x.style.display='none';document.documentElement.style.overflow='hidden';const l=$('#lema');l.style.cssText='font-size:92px;max-width:640px;margin-top:64px';planear();pintar(0);"


def main() -> None:
    (RAIZ / "docs/capturas").mkdir(exist_ok=True)
    for i in ("es", "en"):
        ventana(i, f"portada.{i}.png", 620, PORTADA, 1280, 2)
        ventana(i, f"tablero.{i}.png", 880, "scrollTo(0,0)")
        ventana(i, f"cables.{i}.png", 690, "elegido('programa');$('#que').value='Base Boreal SQL';await fijarse();for(const x of document.querySelectorAll('.frente,.filtros,.tab,.fin'))x.style.display='none';scrollTo(0,0);cables();")
        pantalla(lambda p, i=i: ciudad(i, p), f"consola.{i}.png")
        terminal(f"deadwire --{'todos' if i == 'es' else 'all'}", lambda i=i: consola(i), f"terminal.{i}.png", "#0c0626", 690)
    ventana("en", "vista-previa.png", 640, PORTADA, 1280, 1)


if __name__ == "__main__":
    main()
