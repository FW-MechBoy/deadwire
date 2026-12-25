"""Lo que Linux ya sabe: qué hay instalado y qué está en uso. Solo lee."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any


def _corre(*orden: str, segundos: int = 60) -> str:
    if not shutil.which(orden[0]):
        return ""
    try:
        r = subprocess.run(orden, check=False, capture_output=True, text=True, errors="replace", timeout=segundos, stdin=subprocess.DEVNULL, env={**os.environ, "LC_ALL": "C"})
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout


def contexto() -> dict[str, Any]:
    procesos, conexiones = [], []
    for p in Path("/proc").glob("[0-9]*"):
        try:
            orden = (p / "cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace").strip()
            nombre = (p / "comm").read_text().strip()
            padre = int((p / "stat").read_text().rsplit(")", 1)[1].split()[1])
        except OSError:
            continue
        rutas = []
        for enlace in (p / "exe", p / "cwd"):
            try:
                rutas.append(os.readlink(enlace))
            except OSError:
                pass
        try:
            rutas += [r for d in os.scandir(p / "fd") if (r := os.readlink(d.path)).startswith("/")]
        except OSError:
            pass
        if orden:
            procesos.append({"pid": int(p.name), "padre": padre, "nombre": nombre, "ruta": rutas[0] if rutas else "", "orden": orden, "abre": rutas})
    for linea in _corre("ss", "-Htanp").splitlines():
        c = linea.split()
        if len(c) >= 5 and c[0] in ("LISTEN", "ESTAB"):
            local, puerto = c[3].rsplit(":", 1)
            pid = re.search(r"pid=(\d+)", linea)
            conexiones.append({"puerto": int(puerto) if puerto.isdigit() else 0, "local": local.strip("[]"), "remoto": c[4].rsplit(":", 1)[0].strip("[]").replace("::ffff:", ""), "escucha": c[0] == "LISTEN", "pid": int(pid[1]) if pid else 0})
    servicios = []
    for bloque in _corre("systemctl", "show", "--type=service", "--all", "--property=Id,Description,ExecStart,MainPID,ActiveState,UnitFileState,RequiredBy,FragmentPath").split("\n\n"):
        d = dict(x.split("=", 1) for x in bloque.splitlines() if "=" in x)
        if d.get("Id"):
            dependen = [x for x in d.get("RequiredBy", "").split() if x.endswith(".service")]
            servicios.append({"id": d["Id"].removesuffix(".service"), "nombre": d["Id"].removesuffix(".service"), "que": d.get("Description", ""), "ruta": d.get("ExecStart", "") + " " + d.get("FragmentPath", ""),
                              "pid": int(d.get("MainPID") or 0), "anda": d.get("ActiveState") == "active", "solo": d.get("UnitFileState") == "enabled", "dependen": dependen})
    tareas = []
    for a in (Path("/etc/crontab"), *Path("/etc/cron.d").glob("*")):
        try:
            tareas += [{"nombre": a.name, "ruta": x} for x in a.read_text(errors="replace").splitlines() if x.strip() and not x.startswith("#")]
        except OSError:
            pass
    tareas += [{"nombre": "crontab", "ruta": x} for x in _corre("crontab", "-l").splitlines() if x.strip() and not x.startswith("#")]
    montajes = [{"nombre": "/etc/fstab", "ruta": x} for x in _texto("/etc/fstab").splitlines() if x.strip() and not x.startswith("#")]
    compartidas = [{"nombre": x.split()[0], "ruta": x.split()[0]} for x in _texto("/etc/exports").splitlines() if x.startswith("/")]
    compartidas += [{"nombre": "Samba", "ruta": m[1].strip()} for m in re.finditer(r"^\s*path\s*=\s*(.+)$", _texto("/etc/samba/smb.conf"), re.MULTILINE | re.IGNORECASE)]
    return {"servicios": servicios, "procesos": procesos, "tareas": tareas, "arranque": montajes, "accesos": [], "compartidas": compartidas, "conexiones": conexiones, "roles": [], "programas": programas()}


def _texto(ruta: str) -> str:
    try:
        return Path(ruta).read_text(errors="replace")
    except OSError:
        return ""


def programas() -> list[dict[str, Any]]:
    """Los que alguien pidió instalar; las bibliotecas que vinieron de arrastre no están en la lista, pero se pueden buscar por nombre."""
    pedidos = _corre("apt-mark", "showmanual").split() or [x.split()[0] for x in _corre("pacman", "-Qe").splitlines()] or _corre("rpm", "-qa", "--qf", "%{NAME}\n").split()
    return [{"nombre": n, "version": "", "quien": "", "carpeta": ""} for n in sorted(set(pedidos))]


def paquete_de(ruta: str) -> str:
    """A qué paquete pertenece un archivo o una carpeta."""
    if salida := _corre("dpkg", "-S", "--", ruta):
        return salida.splitlines()[0].rsplit(": ", 1)[0].split(",")[0].split(":")[0]
    if (salida := _corre("rpm", "-qf", "--qf", "%{NAME}\n", "--", ruta)) and "not owned" not in salida:
        return salida.split()[0]
    return _corre("pacman", "-Qqo", "--", ruta).strip().split("\n")[0]


def limitado() -> bool:
    return os.geteuid() != 0


def archivos_de(paquete: str) -> set[str]:
    return set((_corre("dpkg", "-L", "--", paquete) or _corre("rpm", "-ql", "--", paquete) or _corre("pacman", "-Qlq", "--", paquete)).splitlines())


def leer_dpkg(texto: str) -> tuple[dict[str, set[str]], dict[str, int], set[str]]:
    """Quién pide cada paquete, cuánto ocupa y cuáles son esenciales. Las alternativas («a | b») cuentan las dos: ante la duda, hace falta."""
    filas = [f for x in texto.splitlines() if len(f := x.split("\t")) == 6 and f[3].startswith("ii")]
    nombres = re.compile(r"(?:^|[,|])\s*([a-z0-9][a-z0-9+.-]+)")
    ofrecen: dict[str, set[str]] = {}
    for f in filas:
        for x in (f[0], *nombres.findall(f[4])):
            ofrecen.setdefault(x, set()).add(f[0])
    piden: dict[str, set[str]] = {f[0]: set() for f in filas}
    for f in filas:
        for x in nombres.findall(f[5]):
            for p in ofrecen.get(x, ()):
                if p != f[0]:
                    piden[p].add(f[0])
    return piden, {f[0]: int(f[1] or 0) * 1024 for f in filas}, {f[0] for f in filas if f[2] == "yes"}


def tablero() -> tuple[Any, Any, dict[str, int]]:
    """Lo mismo que «arrastra» y «archivos_de», pero de todos los paquetes de una vez: de a uno tardaría minutos."""
    archivos: dict[str, set[str]] = {}
    if texto := _corre("dpkg-query", "-W", "-f", "${Package}\t${Installed-Size}\t${Essential}\t${db:Status-Abbrev}\t${Provides}\t${Pre-Depends}, ${Depends}\n"):
        piden, ocupa, esenciales = leer_dpkg(texto)
        for a in Path("/var/lib/dpkg/info").glob("*.list"):
            archivos.setdefault(a.stem.split(":")[0], set()).update(_texto(str(a)).splitlines())
        return lambda p: (sorted(piden.get(p, ())), p in esenciales, p in piden), lambda p: archivos.get(p, set()), ocupa
    if texto := _corre("pacman", "-Qi"):
        fichas = [{a.strip(): b.strip() for x in f.splitlines() if ":" in x for a, b in (x.split(":", 1),)} for f in texto.split("\n\n") if f.strip()]
        for x in _corre("pacman", "-Ql").splitlines():
            p, _, a = x.partition(" ")
            archivos.setdefault(p, set()).add(a)
        unidad = {"B": 1, "KiB": 1024, "MiB": 1024**2, "GiB": 1024**3}
        ocupa = {f["Name"]: int(float(n) * unidad.get(u, 1)) for f in fichas for n, u in (f["Installed Size"].split(),)}
        pide = {f["Name"]: [] if f["Required By"] == "None" else f["Required By"].split() for f in fichas}
        return lambda p: (pide.get(p, []), p in ("linux", "glibc", "systemd", "pacman", "bash", "base"), p in pide), lambda p: archivos.get(p, set()), ocupa
    for x in _corre("rpm", "-qa", "--qf", "[%{=NAME}\t%{FILENAMES}\n]").splitlines():
        p, _, a = x.partition("\t")
        archivos.setdefault(p, set()).add(a)
    ocupa = {p: int(n) for x in _corre("rpm", "-qa", "--qf", "%{NAME}\t%{SIZE}\n").splitlines() for p, n in (x.split("\t"),) if n.isdigit()}
    return lambda p: ([], False, False), lambda p: archivos.get(p, set()), ocupa          # rpm solo dice quién lo pide de a uno: al tocarlo se averigua


def arrastra(paquete: str) -> tuple[list[str], bool, bool]:
    """Qué más se iría al sacar un paquete, sin sacar nada; si es esencial; y si la respuesta es completa. Una consulta que falló no es un «nadie lo necesita»."""
    def corre(*orden: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(orden, capture_output=True, text=True, errors="replace", timeout=60, stdin=subprocess.DEVNULL, env={**os.environ, "LC_ALL": "C"}, check=False)

    if shutil.which("apt-get"):
        estado = corre("dpkg-query", "-W", "-f", "${Status} ${Essential}", "--", paquete).stdout
        if "ok installed" not in estado:
            raise ValueError("no_programa", paquete)
        r = corre("apt-get", "-s", "remove", "--", paquete)
        otros = re.findall(r"^Remv (\S+)", r.stdout, re.MULTILINE)
        if r.returncode:          # apt no puede calcularlo, por ejemplo con dependencias rotas: al menos, quién lo pide
            otros = re.findall(r"^ [ |](\S+)$", corre("apt-cache", "rdepends", "--installed", "--no-recommends", "--no-suggests", "--no-conflicts", "--no-breaks", "--no-replaces", "--no-enhances", paquete).stdout, re.MULTILINE)
        return sorted(set(otros) - {paquete}), "essential" in r.stdout.lower() or estado.endswith("yes"), not r.returncode
    if shutil.which("rpm"):
        if corre("rpm", "-q", "--", paquete).returncode:
            raise ValueError("no_programa", paquete)
        r = corre("rpm", "-e", "--test", "--", paquete)
        otros = sorted(set(re.findall(r"needed by \(installed\) (\S+)", r.stderr)))
        return otros, bool(re.fullmatch(r"kernel.*|glibc|systemd|rpm|dnf|bash|sudo", paquete)), bool(otros) or not r.returncode
    if shutil.which("pacman"):
        m = re.search(r"^Required By\s*: (.+)$", corre("pacman", "-Qi", "--", paquete).stdout, re.MULTILINE)
        if not m:
            raise ValueError("no_programa", paquete)
        return [] if m[1].strip() == "None" else m[1].split(), paquete in ("linux", "glibc", "systemd", "pacman", "bash", "base"), True
    return [], False, False
