"""Quién usa esto y qué se rompe si se borra. No lee el equipo: trabaja con lo que le pasan."""
from __future__ import annotations

import heapq
import os
import re
import subprocess
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

WINDOWS_NO = re.compile(r"^[a-z]:\\(windows|program files|program files \(x86\)|programdata|users|recovery|boot|efi|system volume information|\$recycle\.bin|perflogs)?$|^[a-z]:\\(windows|recovery|boot|efi|system volume information)\\"
                        r"|^[a-z]:\\(pagefile|swapfile|hiberfil|dumpstack\.log)", re.IGNORECASE)
PERSONA = re.compile(r"^[a-z]:\\users\\[^\\]+(\\appdata(\\(local|roaming|locallow))?)?$|^/home/[^/]+$|^/root$", re.IGNORECASE)
LINUX_NO = re.compile(r"^/(bin|boot|dev|etc|lib|lib32|lib64|proc|run|sbin|sys|usr|var|home|opt|srv|snap)?$|^/(bin|sbin|lib|lib32|lib64|boot|dev|proc|sys|run|etc|usr/(bin|lib|sbin|lib64|share))(/|$)|^/var/(lib|log|cache|spool|www)?$|^/var/lib/(dpkg|rpm|pacman|systemd)(/|$)")
SE_REHACE = {"node_modules": "npm install", "__pycache__": "Python", ".pytest_cache": "pytest", ".ruff_cache": "ruff", ".mypy_cache": "mypy", ".gradle": "Gradle", ".cache": "", "cache": "", "caches": "", "temp": "", "tmp": "", ".venv": "Python", "venv": "Python",
             "thumbnails": "", "code cache": "", "gpucache": "", "crashdumps": "", "windows.old": "Windows"}
PERSONALES = {".jpg", ".jpeg", ".png", ".heic", ".raw", ".mp4", ".mov", ".avi", ".mp3", ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".odt", ".ods", ".psd", ".dwg", ".pst", ".kdbx"}
DATOS = {".mdf", ".ldf", ".ibd", ".vhdx", ".vhd", ".vmdk", ".qcow2", ".vdi", ".sqlite", ".db", ".bak", ".vbk", ".vib"}
COMPARTIDOS = re.compile(r"visual c\+\+|\.net|webview2|directx|openal|java|jre|jdk|driver|controlador|chipset|physx|redistributable|runtime|npcap|winpcap|intel\(r\)|\bsdk\b|antivirus|defender|endpoint|\bagent\b|\bvpn\b|firmware", re.IGNORECASE)


MUESTRA = 60          # shortcut: solo los 60 archivos más nuevos; Windows tarda unos 45 ms por archivo en decir quién lo tiene abierto


def medir(ruta: Path, segundos: float = 12) -> dict[str, Any]:
    """Tamaño, último cambio y qué hay adentro. Corta si tarda demasiado, y lo dice."""
    r: dict[str, Any] = {"bytes": 0, "archivos": 0, "ultimo": 0.0, "personales": 0, "datos": [], "git": [], "completo": True, "muestra": [], "partes": {}}
    fin = time.monotonic() + segundos

    def uno(a: str, nombre: str, parte: str = "") -> None:
        try:
            s = os.lstat(a)
        except OSError:
            r["completo"] = False
            return
        r["bytes"] += s.st_size
        if parte:
            r["partes"][parte] = r["partes"].get(parte, 0) + s.st_size
        r["archivos"] += 1
        r["ultimo"] = max(r["ultimo"], s.st_mtime)
        fin_nombre = os.path.splitext(nombre)[1].lower()
        r["personales"] += fin_nombre in PERSONALES
        if fin_nombre in DATOS:
            r["datos"].append(a)
        heapq.heappush(r["muestra"], (s.st_mtime, a))
        if len(r["muestra"]) > MUESTRA:
            heapq.heappop(r["muestra"])

    if not ruta.is_dir():
        uno(str(ruta), ruta.name)
        return r

    def sin_permiso(_: OSError) -> None:
        r["completo"] = False

    for carpeta, subcarpetas, archivos in os.walk(ruta, onerror=sin_permiso):
        if ".git" in subcarpetas:
            r["git"].append(carpeta)
        parte = os.path.relpath(carpeta, ruta).split(os.sep)[0]
        for a in archivos:
            uno(os.path.join(carpeta, a), a, a if parte == "." else parte)
        if time.monotonic() > fin:
            r["completo"] = False
            break
    return r


def git_sin_guardar(carpetas: list[str]) -> list[str]:
    """Proyectos con cambios que solo están acá. core.fsmonitor va apagado: un proyecto ajeno podría usarlo para correr un programa."""
    salida = []
    for c in carpetas[:20]:
        try:
            orden = ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=" + os.devnull, "-C", c]
            sucio = subprocess.run([*orden, "status", "--porcelain"], capture_output=True, text=True, errors="replace", timeout=10, check=False)
            sin_subir = subprocess.run([*orden, "log", "--branches", "--not", "--remotes", "--oneline", "-1"], capture_output=True, text=True, errors="replace", timeout=10, check=False)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if sucio.stdout.strip() or sin_subir.stdout.strip():
            salida.append(c)
    return salida


def _adentro(texto: str, ruta: str) -> bool:
    """Si la orden nombra algo de esa carpeta. «C:\\App» no es parte de «C:\\App2»."""
    t, r = (texto.lower().replace("/", "\\"), ruta.lower()) if "\\" in ruta else (texto, ruta)
    i = t.find(r)
    while i >= 0:
        if i + len(r) == len(t) or t[i + len(r)] in "\\/\"' ;,":
            return True
        i = t.find(r, i + 1)
    return False


def usos(ruta: str, k: dict[str, Any]) -> list[tuple[Any, ...]]:
    """Quién nombra esa ruta: programas abiertos, servicios, tareas, arranque, accesos directos y carpetas compartidas."""
    hechos: list[tuple[Any, ...]] = []
    padres, mios, yo = {p["pid"]: p["padre"] for p in k["procesos"]}, set(), os.getpid()
    while yo and yo not in mios:          # este programa y la terminal que lo abrió nombran la ruta porque se la acaban de escribir
        mios.add(yo)
        yo = padres.get(yo, 0)
    procesos = sorted({p["nombre"] for p in k["procesos"] if p["pid"] not in mios and (_adentro(p["ruta"], ruta) or _adentro(p["orden"], ruta) or any(_adentro(a, ruta) for a in p.get("abre", ())))})
    servicios = [s for s in k["servicios"] if _adentro(s["ruta"] or "", ruta)]
    if servicios:
        hechos.append(("no", "u_servicio", [s["nombre"] for s in servicios]))
    if procesos:
        hechos.append(("no", "u_abierto", procesos))
    for clave, nivel, que in (("tareas", "ojo", "u_tarea"), ("arranque", "ojo", "u_arranque"), ("compartidas", "no", "u_compartida"), ("accesos", "ojo", "u_acceso")):
        if n := sorted({x["nombre"] for x in k[clave] if _adentro(x["ruta"] or "", ruta) or clave == "compartidas" and _adentro(ruta, x["ruta"])}):
            hechos.append((nivel, que, n))
    return hechos


def _veredicto(hechos: list[tuple[Any, ...]]) -> str:
    niveles = {h[0] for h in hechos}
    return "no" if "no" in niveles else "ojo" if "ojo" in niveles else "si"


def ver_ruta(texto: str, k: dict[str, Any], abiertos: Callable[[list[str]], list[str]] = lambda _: [], paquete_de: Callable[[str], str] = lambda _: "", ahora: float | None = None) -> dict[str, Any]:
    ruta = Path(os.path.abspath(os.path.expanduser(texto.strip().strip('"'))))
    if not ruta.exists():
        raise ValueError("no_existe", texto)
    r = str(ruta)
    if (WINDOWS_NO if "\\" in r else LINUX_NO).search(r.rstrip("\\") if len(r) > 3 else r[:2] + "\\"):
        return {"tipo": "ruta", "que": r, "veredicto": "no", "hechos": [("no", "del_sistema")], "como": "nada"}
    if PERSONA.search(r):
        return {"tipo": "ruta", "que": r, "veredicto": "no", "hechos": [("no", "de_usuario")], "como": "nada"}
    m, hechos, como = medir(ruta), usos(r, k), "papelera"
    if "\\" in r:
        duenos = [p for p in k["programas"] if len(p["carpeta"]) > 3 and _adentro(r, p["carpeta"])]
        if duenos:
            hechos.insert(0, ("no", "de_programa", max(duenos, key=lambda p: len(p["carpeta"]))["nombre"]))
            como = "desinstalar"
        elif dentro := [p["nombre"] for p in k["programas"] if len(p["carpeta"]) > 3 and _adentro(p["carpeta"], r)]:
            hechos.insert(0, ("no", "tiene_programas", dentro))
            como = "desinstalar"
    elif paquete := paquete_de(r):
        hechos.insert(0, ("no", "de_paquete", paquete))
        como = "desinstalar"
    if _veredicto(hechos) != "no" and (quienes := abiertos([a for _, a in m["muestra"]])):          # es lo más lento: no hace falta si ya se sabe que no
        hechos.append(("no", "u_abierto", quienes))
    rehace = next((x for x in (ruta.name.lower(),) if x in SE_REHACE), "")
    if rehace:
        hechos.append(("bien", "se_rehace", SE_REHACE[rehace]))
    if m["datos"]:
        hechos.append(("ojo", "datos", [os.path.basename(x) for x in m["datos"]]))
    if m["personales"] and not rehace and como != "desinstalar":
        hechos.append(("ojo", "personales", m["personales"]))
    if m["git"] and (g := git_sin_guardar(m["git"])):
        hechos.append(("ojo", "git", [os.path.basename(x) for x in g]))
    if m["archivos"]:
        dias = int(((ahora or time.time()) - m["ultimo"]) / 86400)
        hechos.append(("ojo" if dias < 30 and not rehace else "bien", "ultimo", dias))
    if not m["completo"]:
        hechos.append(("ojo", "incompleto"))
    return {"tipo": "ruta", "que": r, "bytes": m["bytes"], "archivos": m["archivos"], "partes": sorted(m["partes"].items(), key=lambda x: -x[1])[:5], "veredicto": _veredicto(hechos), "hechos": hechos, "como": como}


def _puertos(pids: set[int], k: dict[str, Any]) -> tuple[list[int], list[str]]:
    """En qué puertos atienden esos procesos y qué otros equipos están conectados ahora."""
    escucha = {c["puerto"] for c in k["conexiones"] if c["escucha"] and c["pid"] in pids}
    afuera = {c["remoto"] for c in k["conexiones"] if not c["escucha"] and c["puerto"] in escucha and c["pid"] in pids and not re.match(r"127\.|::1$|0\.0\.0\.0", c["remoto"]) and c["remoto"] != c["local"]}
    return sorted(escucha), sorted(afuera)


def _conectados(pids: set[int], k: dict[str, Any]) -> list[tuple[Any, ...]]:
    puertos, afuera = _puertos(pids, k)
    return ([("no", "conectados", afuera)] if afuera else []) + ([("ojo", "atiende", [str(p) for p in puertos])] if puertos else [])


def ver_servicio(nombre: str, k: dict[str, Any]) -> dict[str, Any]:
    s = next((s for s in k["servicios"] if nombre.lower() in (s["id"].lower(), s["nombre"].lower())), None)
    if not s:
        raise ValueError("no_servicio", nombre)
    hechos: list[tuple[Any, ...]] = [("dato", "es", s["que"])] if s["que"] else []
    if re.search(r"\\windows\\|^\S*\\systemroot", s["ruta"] or "", re.IGNORECASE) or re.search(r"/(usr/)?lib/systemd/systemd", s["ruta"] or ""):
        hechos.append(("no", "servicio_sistema"))
    if s["dependen"]:
        hechos.append(("no", "dependen", s["dependen"]))
    hechos.append(("ojo", "anda") if s["anda"] else ("bien", "parado"))
    if s["solo"]:
        hechos.append(("ojo", "arranca_solo"))
    if s["pid"] and sum(x["pid"] == s["pid"] for x in k["servicios"]) == 1:          # varios servicios de Windows comparten proceso: sus puertos no se pueden repartir
        hechos += _conectados({s["pid"]}, k)
    return {"tipo": "servicio", "que": s["nombre"], "veredicto": _veredicto(hechos), "hechos": hechos, "como": "parar"}


def _abierto(p: dict[str, Any], k: dict[str, Any]) -> float:
    """La última vez que alguien lo abrió, por su programa o por su acceso directo."""
    nombres = {a["nombre"].lower() for a in k["accesos"] if _adentro(a["ruta"], p["carpeta"])} | {p["nombre"].lower()}
    return max((u["cuando"] for u in k["usos"] if _adentro(u["ruta"], p["carpeta"]) or u["ruta"].lower().endswith(".lnk") and re.split(r"[\\/]", u["ruta"])[-1][:-4].lower() in nombres), default=0)


def _del_paquete(archivos: set[str]) -> list[tuple[Any, ...]]:
    """Lo que un paquete deja en el sistema y se usa sin que figure abierto."""
    if any(re.match(r"/boot/|(/usr)?/lib/(modules|firmware|grub)/", a) for a in archivos):
        return [("no", "esencial")]
    if any(re.match(r"(/usr)?(/local)?/s?bin/.", a) for a in archivos):
        return [("ojo", "en_path")]
    if any(re.search(r"\.so(\.|$)", a) for a in archivos):
        return [("ojo", "compartido")]
    return [("ojo", "es_lista")] if archivos and all(a == "/." or "/usr/share/".startswith(a + "/") or a.startswith(("/usr/share/doc", "/usr/share/lintian")) for a in archivos) else []


def ver_programa(nombre: str, k: dict[str, Any], arrastra: Callable[[str], tuple[list[str], bool, bool]] | None = None, archivos_de: Callable[[str], set[str]] = lambda _: set(), ahora: float | None = None) -> dict[str, Any]:
    p = next((p for p in k["programas"] if p["nombre"].lower() == nombre.lower()), None) or (arrastra and re.fullmatch(r"[\w.+-]+", nombre) and {"nombre": nombre, "carpeta": "", "quien": ""})
    if not p:
        raise ValueError("no_programa", nombre)
    hechos: list[tuple[Any, ...]] = [("dato", "de", p["quien"].rstrip("."))] if p["quien"] else []
    if arrastra:
        otros, esencial, completo = arrastra(p["nombre"])
        if esencial:
            hechos.append(("no", "esencial"))
        if otros:
            hechos.append(("no", "arrastra", otros))
        elif completo:
            hechos.append(("bien", "no_arrastra"))
        if not completo:
            hechos.append(("ojo", "no_se_supo"))
        archivos = archivos_de(p["nombre"])          # el servicio puede llamarse distinto: el de openssh-server es ssh
        ids = {p["nombre"]} | {os.path.basename(a)[:-8] for a in archivos if a.endswith(".service")}
        suyos = [s for s in k["servicios"] if s["anda"] and s["id"] in ids]
        hechos += _del_paquete(archivos)
        if abiertos := sorted({x["nombre"] for x in k["procesos"] if x["ruta"] in archivos and x["pid"] not in {s["pid"] for s in suyos}}):
            hechos.append(("no", "u_abierto", abiertos))
        if suyos:
            hechos.append(("no", "u_servicio", [s["nombre"] for s in suyos]))
            hechos += _conectados({s["pid"] for s in suyos if s["pid"]}, k)
    else:
        if COMPARTIDOS.search(p["nombre"]):
            hechos.append(("no", "compartido"))
        if len(p["carpeta"]) > 3:
            # Quien lo saca espera que se vayan sus propios servicios y accesos: se avisa, no se prohíbe. Lo que sí importa es si otros equipos lo usan.
            hechos += [("ojo", *h[1:]) for h in usos(p["carpeta"], k) if h[1] != "u_acceso"]
            hechos += _conectados({x["pid"] for x in k["procesos"] if _adentro(x["ruta"], p["carpeta"])}, k)
            if any(_adentro(x["ruta"], p["carpeta"]) for x in k.get("path", ())):
                hechos.append(("ojo", "en_path"))
            if "\\" in p["carpeta"] and not os.path.isdir(p["carpeta"]):
                return {"tipo": "programa", "que": p["nombre"], "veredicto": "si", "hechos": [("bien", "no_esta")], "como": "desinstalar", "ocupa": False}
            if "usos" in k and (ultima := _abierto(p, k)):
                dias = max(0, int(((ahora or time.time()) - ultima) / 86400))
                hechos.append(("ojo" if dias < 90 else "bien", "lo_abriste", dias))
            elif "usos" in k:
                hechos.append(("bien", "sin_abrir"))
        else:
            hechos.append(("ojo", "sin_carpeta"))
    return {"tipo": "programa", "que": p["nombre"], "veredicto": _veredicto(hechos), "hechos": hechos, "como": "desinstalar"}


def ver_todos(k: dict[str, Any], arrastra: Callable[[str], tuple[list[str], bool, bool]] | None = None, archivos_de: Callable[[str], set[str]] = lambda _: set(), ocupa: dict[str, int] | None = None) -> list[dict[str, Any]]:
    """Todos los programas con las mismas reglas que de a uno: primero los que se pueden sacar, y de esos, los más grandes."""
    ocupa = ocupa or {}
    salida = [v | {"bytes": (p.get("bytes") or ocupa.get(p["nombre"], 0)) if v.get("ocupa", True) else 0} for p in k["programas"] for v in (ver_programa(p["nombre"], k, arrastra, archivos_de),)]
    return sorted(salida, key=lambda v: (("si", "ojo", "no").index(v["veredicto"]), -v["bytes"], v["que"].lower()))


def ver_equipo(nombre: str, k: dict[str, Any]) -> dict[str, Any]:
    """¿Se puede apagar este equipo? Una mirada no alcanza para decir que sí: lo mejor que contesta es «ojo»."""
    nombres = {p["pid"]: p["nombre"] for p in k["procesos"]}
    por: dict[str, set[str]] = {}
    for pid in {c["pid"] for c in k["conexiones"] if c["escucha"]}:
        for remoto in _puertos({pid}, k)[1]:
            por.setdefault(nombres.get(pid) or ":" + "/".join(map(str, _puertos({pid}, k)[0])), set()).add(remoto)
    hechos: list[tuple[Any, ...]] = [("no", "usa_ahora", q, sorted(r)) for q, r in sorted(por.items(), key=lambda x: -len(x[1]))]
    if k["roles"]:
        hechos.append(("no", "roles", k["roles"]))
    if k["compartidas"]:
        hechos.append(("ojo", "comparte", [c["nombre"] for c in k["compartidas"]]))
    if not por:
        hechos.append(("bien", "nadie_ahora"))
    hechos.append(("ojo", "una_mirada"))
    return {"tipo": "equipo", "que": nombre, "veredicto": _veredicto(hechos), "hechos": hechos, "como": "apagar"}
