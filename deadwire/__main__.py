"""deadwire: abre la ventana, o contesta en la terminal. Solo lee."""
from __future__ import annotations

import argparse
import os
import platform
import re
import sys
from typing import Any

from . import __version__, consola, motor, terminal, textos
from .consola import tamano

WINDOWS = os.name == "nt"
if WINDOWS:
    from . import windows as sistema
else:
    from . import linux as sistema  # type: ignore[no-redef]

COLOR = {"vivo": "1;38;2;255;61;127", "ambar": "1;38;2;255;161;46", "libre": "1;38;2;79;227;193", "gris": "38;2;183;156;204", "": "1"}
NIVEL = {"no": "vivo", "ojo": "ambar", "si": "libre", "bien": "libre", "dato": "gris"}


class Equipo:
    """Mira este equipo de nuevo en cada pregunta, porque lo que está en uso cambia."""

    def __init__(self, t: dict[str, Any]) -> None:
        self.t = t

    def _mirar(self) -> dict[str, Any]:
        k = sistema.contexto()
        if not k["procesos"] or WINDOWS and not k["servicios"]:          # siempre hay alguno: no pudo leer, y sin eso todo parecería libre
            raise ValueError("no_lei")
        return k

    def tablero(self) -> list[dict[str, Any]]:
        return [textos.ficha(self.t, v) for v in motor.ver_todos(self._mirar(), *(() if WINDOWS else sistema.tablero()))]

    def borrar(self, tipo: str, que: str) -> dict[str, Any]:
        k = self._mirar()
        arrastra = None if WINDOWS else sistema.arrastra
        if tipo == "programa":
            v = motor.ver_programa(que, k, arrastra, *(() if WINDOWS else (sistema.archivos_de,)))
        elif tipo == "servicio":
            v = motor.ver_servicio(que, k)
        elif tipo == "equipo":
            v = motor.ver_equipo(platform.node(), k)
        else:
            v = motor.ver_ruta(que, k, **({"abiertos": sistema.abiertos} if WINDOWS else {"paquete_de": sistema.paquete_de}))
        return textos.veredicto(self.t, v, WINDOWS, sistema.limitado())


def pintar(texto: str, color: str) -> str:
    # Los nombres vienen de archivos y registros: sin los caracteres de control no pueden escribirle órdenes a la terminal.
    texto = re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", "", texto)
    return f"\x1b[{COLOR[color]}m{texto}\x1b[0m" if sys.stdout.isatty() and not os.environ.get("NO_COLOR") else texto


def mostrar_veredicto(v: dict[str, Any], u: dict[str, Any]) -> int:
    print(f"\n{pintar('  ' + v['titulo'].upper() + '  ', NIVEL[v['nivel']])} {v['que']}\n  {v['txt']}")
    if v["bytes"]:
        print("  " + pintar(f"{u['ocupa']} {tamano(v['bytes'])} · {v['archivos']} {u['archivos']}", "gris"))
    print()
    for h in v["hechos"]:
        print(f"  {pintar({'no': '●━━━━●', 'ojo': '●━ ━ ●', 'bien': '●━  ━●', 'dato': '      '}[h['nivel']], NIVEL[h['nivel']])} {pintar(h['txt'], '' if h['nivel'] != 'dato' else 'gris')}")
    print("\n" + "".join(f"  {x}\n" for x in (v["como"], ) if x) + "  " + pintar(v["no_mira"], "gris") + "\n")
    return {"si": 0, "ojo": 1, "no": 2}[v["nivel"]]


def mostrar_tablero(e: Equipo) -> int:
    fichas, u = e.tablero(), e.t["ui"]
    libres = [f for f in fichas if f["nivel"] == "si"]
    print("\n  " + pintar(u["libres"].format(len(libres)) if libres else u["sin_libres"], "libre") + (" " + u["recuperas"].format(tamano(sum(f["bytes"] for f in libres))) if any(f["bytes"] for f in libres) else "") + "\n")
    for f in fichas:
        print(f"  {pintar({'no': '●━━━━●', 'ojo': '●━ ━ ●', 'si': '●━  ━●'}[f['nivel']], NIVEL[f['nivel']])} {(tamano(f['bytes']) if f['bytes'] else ''):>9}  {pintar(f['que'], '')}  {pintar(f['txt'], 'gris')}")
    print()
    return 0


def buscar_cual(e: Equipo, que: str) -> dict[str, Any]:
    """En la terminal no hace falta decir qué es: primero prueba como ruta, después como programa y después como servicio."""
    if os.path.exists(os.path.expanduser(que)):
        return e.borrar("ruta", que)
    for tipo in ("servicio", "programa"):
        try:
            return e.borrar(tipo, que)
        except ValueError:
            pass
    raise ValueError("no_existe", que)


def preguntar(e: Equipo) -> int:
    if terminal.sirve():
        return consola.abrir(e, buscar_cual)
    c, u = e.t["consola"], e.t["ui"]
    print("\n" + pintar("deadwire", "vivo") + pintar(" ●━━━━  ━━━━●", "ambar") + "\n" + pintar(u["solo_lee"], "gris") + "\n" + c["equipo"])
    while True:
        try:
            if not (que := input("\n" + c["que"] + ": ").strip()):
                return 0
            print(pintar(u["mirando"] + "...", "gris"))
            mostrar_veredicto(e.borrar("equipo", "") if que.lower() in ("equipo", "machine") else buscar_cual(e, que), u)
        except (EOFError, KeyboardInterrupt):
            return 0
        except (ValueError, OSError, RuntimeError) as x:
            print(pintar(textos.decir(e.t, x), "vivo"))


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if WINDOWS:
        os.system("")          # prende los colores de la consola vieja
    previo = argparse.ArgumentParser(add_help=False)
    previo.add_argument("--idioma", "--lang", choices=("es", "en"), default=textos.idioma_del_sistema())
    idioma = previo.parse_known_args()[0].idioma
    t = textos.TEXTOS[idioma]
    a = t["ayuda"]
    p = argparse.ArgumentParser(prog="deadwire", description=a["que"])
    p.add_argument("--version", action="version", version=f"Deadwire {__version__}. {t['consola']['hecho']}: https://github.com/FW-MechBoy/deadwire")
    p.add_argument("--idioma", "--lang", choices=("es", "en"), help=a["idioma"])
    p.add_argument("--consola", "--console", action="store_true", help=a["consola"])
    p.add_argument("--todos", "--all", action="store_true", help=a["todos"])
    p.add_argument("cosa", nargs="?", default="", help=a["cosa"])
    for opcion, otra, tipo in (("--programa", "--program", "programa"), ("--servicio", "--service", "servicio"), ("--equipo", "--machine", "equipo")):
        p.add_argument(opcion, otra, dest="tipo", action="store_const", const=tipo, help=a[tipo])
    d = p.parse_args()
    e = Equipo(t)
    if d.cosa or d.tipo or d.todos:
        if not d.todos and not d.cosa and d.tipo != "equipo":
            p.error(a["cosa"])
        try:
            if d.todos:
                return mostrar_tablero(e)
            return mostrar_veredicto(e.borrar(d.tipo, d.cosa) if d.tipo else buscar_cual(e, d.cosa), t["ui"])
        except BrokenPipeError:          # lo cortó otro comando, como head: no es un error
            raise
        except (ValueError, OSError, RuntimeError) as x:
            print(textos.decir(t, x), file=sys.stderr)
            return 3
    if d.consola or not WINDOWS and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return preguntar(e)
    from .ventana import Ventana
    salida = Ventana(e, idioma, sistema).abrir()
    return preguntar(e) if salida == 2 and sys.stdin and sys.stdin.isatty() else salida          # sin navegador, la consola


def correr() -> int:
    try:
        salida = main()
        if sys.stdout:          # con pythonw no hay
            sys.stdout.flush()
        return salida
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())          # para que Python no se queje al cerrar
        return 0


if __name__ == "__main__":
    sys.exit(correr())
