"""La ciudad en la terminal: arriba los programas como edificios, abajo la lista, y con ENTER los cables de cada uno."""
from __future__ import annotations

import platform
import random
import textwrap
import time
import zlib
from typing import Any

from . import textos
from .terminal import Pantalla, Tarea, mezclar, rgb

FONDO, TINTA, GRIS, CAJA = rgb("0c0626"), rgb("f8eeff"), rgb("b9aee0"), rgb("2a1560")
COLOR = {"no": rgb("ff3d7f"), "ojo": rgb("ffa12e"), "si": rgb("4fe3c1"), "bien": rgb("4fe3c1"), "dato": GRIS}
LUCES = {"no": (rgb("ff3d7f"), rgb("ff9ec0"), rgb("ffd9a8")), "ojo": (rgb("ffa12e"), rgb("ffc873"), rgb("ff7a3d"))}
CABLE = {"no": "●━━━━●", "ojo": "●━ ━ ●", "si": "●━  ━●", "bien": "●━  ━●", "dato": "      "}
CIELO = [(0.0, rgb("0c0626")), (0.45, rgb("2a0f5c")), (0.8, rgb("7a1f78")), (1.0, rgb("e2487f"))]
CASA, PASO = 7, 8          # ancho de un edificio, y de un edificio con su calle


def tamano(b: float) -> str:
    for u in ("B", "KB", "MB", "GB"):
        if b < 1024:
            return f"{b:.0f} {u}" if u in ("B", "KB") else f"{b:.1f} {u}"
        b /= 1024
    return f"{b:.1f} TB"


def _cielo(donde: float) -> Any:
    for (a, c), (b, d) in zip(CIELO, CIELO[1:]):
        if donde <= b:
            return mezclar(c, d, (donde - a) / (b - a))
    return CIELO[-1][1]


def _azar(texto: str) -> random.Random:
    return random.Random(zlib.crc32(texto.encode("utf-8", "replace")))


def ciudad(fichas: list[dict[str, Any]], ancho: int, alto: int, camara: float, elegido: str, ver: str, ahora: float) -> tuple[list[list[Any]], dict[str, tuple[int, int]]]:
    """Los puntos del dibujo, y dónde quedó el techo de cada edificio."""
    suelo = alto - 2
    puntos = [[_cielo(y / suelo)] * ancho for y in range(suelo)] + [[rgb("170a3c")] * ancho, [FONDO] * ancho]
    for x in range(24, ancho):          # a la izquierda va el título
        z = _azar(f"estrella {x}")
        if z.random() < 0.3:
            puntos[int(suelo * (0.02 + z.random() * 0.5))][x] = mezclar(_cielo(0.2), TINTA, 0.25 + z.random() * 0.5)
    lx, ly, lr = ancho * 0.8, suelo * 0.42, suelo * 0.34
    for y in range(suelo):
        for x in range(max(0, int(lx - lr * 2)), min(ancho, int(lx + lr * 2) + 1)):
            lejos = ((x - lx) ** 2 + (y - ly) ** 2) ** 0.5 / lr
            if lejos < 1:
                puntos[y][x] = mezclar(rgb("ffe3c2"), rgb("ff6f91"), min(1, max(0, (y - ly + lr) / (2 * lr))))
            elif lejos < 1.7:
                puntos[y][x] = mezclar(rgb("ff8fa9"), puntos[y][x], 0.55 + 0.45 * (lejos - 1) / 0.7)
    for x in range(ancho):          # los de atrás son decorado
        for y in range(suelo - int(suelo * (0.12 + _azar(f"lejos {int(x + camara * 0.3) // 5}").random() * 0.22)), suelo):
            puntos[y][x] = rgb("4a1868")
    techos = {}
    for i, f in enumerate(fichas):
        izq = round(i * PASO - camara)
        if izq <= -CASA or izq >= ancho:
            continue
        z, n, marcado = _azar(f["que"]), f["nivel"], f["que"] == elegido
        alta = 3 + round((min(1, f["bytes"] / 5e10) ** 0.29 if f["bytes"] else z.random() * 0.12) * (suelo * 0.86 - 3))
        techos[f["que"]] = (izq, suelo - alta)
        fondo, borde = (rgb("0a0722"), COLOR["si"]) if n == "si" else (rgb("20104f"), mezclar(COLOR[n], FONDO, 0.25))
        for fila in range(alta):
            y = suelo - 1 - fila
            for c in range(CASA):
                cual = z.random()
                if not 0 <= izq + c < ancho:
                    continue
                ventana = c % 2 == 1 and fila % 2 == 1 and fila < alta - 1
                if fila == alta - 1 or n == "si" and c in (0, CASA - 1) or marcado and c in (0, CASA - 1):
                    color = TINTA if marcado else borde
                elif ventana and n != "si" and cual < (0.8 if n == "no" else 0.5):
                    color = LUCES[n][int(cual * 97) % 3]
                else:
                    color = rgb("1d1950" if n == "si" else "3a2080") if ventana else mezclar(fondo, FONDO, 0.45) if c > 4 and n != "si" else fondo
                puntos[y][izq + c] = mezclar(color, puntos[y][izq + c], 0.82) if ver and n != ver else color
    for i in range(max(2, ancho // 12)):          # autos
        z = _azar(f"auto {i}")
        ida = 1 if z.random() < 0.5 else -1
        x = int(z.random() * ancho + ida * ahora * (5 + z.random() * 9) - camara) % ancho
        for cola in range(3):
            puntos[alto - (2 if ida > 0 else 1)][(x - ida * cola) % ancho] = mezclar(COLOR["no" if ida > 0 else "ojo"], FONDO, cola * 0.35)
    return puntos, techos


class Consola:
    def __init__(self, e: Any, buscar: Any) -> None:
        self.e, self.buscar, self.u, self.c = e, buscar, e.t["ui"], e.t["consola"]
        self.fichas: list[dict[str, Any]] = []
        self.calle: list[dict[str, Any]] = []
        self.fila = self.arriba = 0
        self.camara, self.ver, self.busca, self.modo, self.texto, self.error = 0.0, "", "", "", "", ""
        self.veredicto: dict[str, Any] | None = None
        self.tarea: Tarea | None = Tarea(e.tablero)
        self.leyendo = self.u["leyendo"]

    def lista(self) -> list[dict[str, Any]]:
        return [f for f in self.fichas if (not self.ver or f["nivel"] == self.ver) and self.busca.lower() in f["que"].lower()]

    def poner(self, fichas: list[dict[str, Any]]) -> None:
        self.fichas, self.calle = fichas, sorted(fichas, key=lambda f: zlib.crc32(f["que"].encode("utf-8", "replace")))

    def avanzar(self) -> None:
        """Recibe lo que terminó de averiguarse."""
        if self.tarea and self.tarea.lista:
            t, self.tarea = self.tarea, None
            if t.falla:
                self.error = textos.decir(self.e.t, t.falla)
            elif isinstance(t.valor, list):
                self.poner(t.valor)
            else:
                self.veredicto, self.arriba = t.valor, 0

    def preguntar(self, que: str, tipo: str = "") -> None:
        self.error, self.leyendo = "", self.u["mirando"]
        equipo = not tipo and que.lower() in ("equipo", "machine")
        self.tarea = Tarea(lambda: self.e.borrar("equipo", "") if equipo else self.e.borrar(tipo, que) if tipo else self.buscar(self.e, que))

    def tocar(self, k: str, pagina: int) -> bool:
        """Una tecla. Devuelve si hay que salir."""
        if self.modo:
            if k == "esc":
                self.busca, self.modo, self.texto = "" if self.modo == "buscar" else self.busca, "", ""
            elif k == "enter":
                modo, self.modo = self.modo, ""
                if modo == "otra" and self.texto.strip():
                    self.preguntar(self.texto.strip())
                self.texto = ""
            elif k == "borrar" or len(k) == 1:
                self.texto = self.texto[:-1] if k == "borrar" else self.texto + k
                if self.modo == "buscar":
                    self.busca, self.fila = self.texto, 0
            elif k in ("arriba", "abajo") and self.modo == "buscar":
                self.modo = ""
            return False
        if k.lower() == "q":
            return True
        if self.tarea:
            return False
        salto = {"arriba": -1, "abajo": 1, "repag": -pagina, "avpag": pagina, "inicio": -10**6, "fin": 10**6}.get(k, 0)
        if k.lower() == "o":
            self.modo, self.texto, self.error = "otra", "", ""
        elif self.veredicto:
            if k in ("esc", "enter", "borrar", "izq"):
                self.veredicto, self.arriba = None, 0
            self.arriba += salto
        elif k == "esc":
            self.busca, self.ver, self.error = "", "", ""
        elif k == "/":
            self.modo, self.texto, self.busca = "buscar", "", ""
        elif k.lower() == "f":
            orden = ["", "si", "ojo", "no"]
            self.ver, self.fila = orden[(orden.index(self.ver) + 1) % 4], 0
        elif k == "enter" and self.lista():
            self.preguntar(self.lista()[self.fila]["que"], "programa")
        self.fila = max(0, min(self.fila + (0 if self.veredicto else salto), len(self.lista()) - 1))
        return False

    def _detalle(self, ancho: int) -> list[list[tuple[str, Any, bool]]]:
        v, u = self.veredicto or {}, self.u
        largo, ancho, salida = max(20, ancho - 14), max(20, ancho - 6), []          # type: ignore[var-annotated]
        salida += [[(f" {v['titulo'].upper()} ", COLOR[v["nivel"]], True), ("  " + v["que"], TINTA, True)], [(v["txt"], GRIS, False)]]
        if v["bytes"]:
            salida.append([(f"{u['ocupa']} {tamano(v['bytes'])}, {v['archivos']} {u['archivos']}", GRIS, False)])
        salida.append([])
        for h in v["hechos"]:
            for i, x in enumerate(textwrap.wrap(h["txt"], largo) or [""]):
                salida.append([(CABLE[h["nivel"]] if not i else "      ", COLOR[h["nivel"]], True), ("  " + x, TINTA if h["nivel"] != "dato" else GRIS, False)])
            salida += [[("        · " + str(x), GRIS, False)] for x in h["cosas"]]
        if len(v["partes"]) > 1:
            salida += [[], [(u["adentro"], TINTA, True)]]
            for n, b in v["partes"]:
                salida.append([(f"{n[:24]:<25}", TINTA, False), ("█" * max(1, round(24 * b / v["partes"][0][1])), COLOR["ojo"], False), (" " + tamano(b), GRIS, False)])
        salida.append([])
        salida += [[(x, TINTA, True)] for x in textwrap.wrap(v["como"], ancho)] + [[(x, GRIS, False)] for x in textwrap.wrap(v["no_mira"], ancho)]
        return salida

    def dibujar(self, p: Pantalla, ahora: float) -> int:
        """Dibuja todo y devuelve cuántas filas entran en la lista."""
        p.limpiar()
        u, lista = self.u, self.lista()
        filas = 0 if p.alto < 16 else min(16, max(6, int(p.alto * 0.42)))
        actual = lista[self.fila] if lista and self.fila < len(lista) else None
        quien = self.veredicto["que"] if self.veredicto else actual["que"] if actual else ""
        if filas:
            lugar = next((i for i, f in enumerate(self.calle) if f["que"] == quien), 0)
            meta = max(0, min(lugar * PASO - p.ancho * 0.45, len(self.calle) * PASO - p.ancho)) if len(self.calle) * PASO > p.ancho else (len(self.calle) * PASO - p.ancho) / 2
            self.camara = meta if abs(meta - self.camara) < 1 else self.camara + (meta - self.camara) * 0.3
            puntos, techos = ciudad(self.calle, p.ancho, filas * 2, self.camara, quien, self.ver, ahora)
            p.pixeles(0, puntos)
            if quien in techos:
                x, y = techos[quien]
                nombre = f" {quien[:34]} "
                p.escribir(max(4 if x < 40 else 0, y // 2 - 1), max(0, min(x - len(nombre) // 2 + 3, p.ancho - len(nombre))), nombre, FONDO, TINTA, True)
            x = p.escribir(1, 2, "∿", COLOR["no"], fuerte=True)
            x = p.escribir(1, p.escribir(1, x, "∿", COLOR["ojo"], fuerte=True) + 1, "deadwire", TINTA, fuerte=True)
            p.escribir(2, 2, u["lema"], GRIS)
            p.escribir(1, x + 2, limpio, GRIS) if (limpio := platform.node()[:24]) else None
            p.escribir(3, 2, self.c["hecho"], GRIS)
        y = filas + 1
        libres = [f for f in self.fichas if f["nivel"] == "si"]
        visibles = max(1, p.alto - y - 4)
        if self.error:
            for i, x in enumerate(textwrap.wrap(self.error, max(20, p.ancho - 6))[:3]):
                p.escribir(y + i, 2, x, COLOR["no"], fuerte=True)
        elif self.tarea:
            p.escribir(y, 2, self.leyendo, TINTA, fuerte=True)
            largo = p.ancho - 4
            for x in range(largo):
                cerca = (ahora * 40 - x) % largo
                p.escribir(y + 2, 2 + x, "━", mezclar(COLOR["no"], CAJA, min(1, cerca / 18)))
        elif self.veredicto:
            lineas = self._detalle(p.ancho)
            visibles = max(1, p.alto - y - 2)
            self.arriba = max(0, min(self.arriba, len(lineas) - visibles))
            for i, linea in enumerate(lineas[self.arriba:self.arriba + visibles]):
                x = 2
                for j, (t, color, fuerte) in enumerate(linea):
                    sello = self.arriba + i == 0 and j == 0
                    x = p.escribir(y + i, x, t, FONDO if sello else color, color if sello else None, fuerte)
        elif self.fichas:
            x = p.escribir(y, 2, u["libres"].format(len(libres)) if libres else u["sin_libres"], COLOR["si"], fuerte=True)
            if suma := sum(f["bytes"] for f in libres):
                p.escribir(y, x + 1, u["recuperas"].format(tamano(suma)), TINTA)
            self.arriba = max(0, min(max(self.arriba, self.fila - visibles + 1), self.fila, max(0, len(lista) - visibles)))
            for i, f in enumerate(lista[self.arriba:self.arriba + visibles]):
                elegida, fila = self.arriba + i == self.fila, y + 2 + i
                if elegida:
                    p.escribir(fila, 0, " " * p.ancho, TINTA, CAJA)
                    p.escribir(fila, 0, "▌", COLOR["no"])
                p.escribir(fila, 2, CABLE[f["nivel"]], COLOR[f["nivel"]], fuerte=True)
                p.escribir(fila, 10, f"{tamano(f['bytes']) if f['bytes'] else '':>9}", COLOR[f["nivel"]] if elegida else GRIS)
                corte = max(12, min(46, p.ancho - 50))
                p.escribir(fila, 21, f["que"][:corte], TINTA, fuerte=True)
                p.escribir(fila, 23 + corte, f["txt"], GRIS)
            if not lista:
                p.escribir(y + 2, 2, self.c["nada"], GRIS)
        if self.modo:
            x = p.escribir(p.alto - 1, 2, self.c[self.modo] + ": ", COLOR["ojo"], fuerte=True)
            p.escribir(p.alto - 1, x, self.texto[-max(10, p.ancho - x - 4):] + "▏", TINTA)
        else:
            x = 2
            for tecla, que in self.c["teclas_ver" if self.veredicto else "teclas"]:
                if x + len(tecla) + len(que) + 3 < p.ancho:
                    x = p.escribir(p.alto - 1, p.escribir(p.alto - 1, x, f" {tecla} ", FONDO, COLOR["ojo"], True) + 1, que, GRIS) + 2
            if self.ver and not self.veredicto:
                p.escribir(p.alto - 2, 2, f"{u['filtro'][self.ver]} ({len(lista)})", COLOR[self.ver], fuerte=True)
        return visibles


def abrir(e: Any, buscar: Any) -> int:
    c = Consola(e, buscar)
    with Pantalla(FONDO) as p:
        try:
            while True:
                c.avanzar()
                pagina = c.dibujar(p, time.monotonic())
                p.mostrar()
                if c.tocar(p.tecla(0.12), pagina):
                    return 0
        except KeyboardInterrupt:
            return 0
