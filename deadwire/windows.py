"""Lo que Windows ya sabe: qué hay instalado y qué está en uso. Solo lee."""
from __future__ import annotations

import codecs
import ctypes
import json
import os
import re
import struct
import subprocess
from ctypes import wintypes
from pathlib import Path
from typing import Any

try:
    import winreg
except ImportError:          # las pruebas de este archivo también corren en Linux
    winreg = None  # type: ignore[assignment]

AQUI = Path(__file__).parent
DESINSTALAR = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"


DEL_INSTALADOR = re.compile(r"\\(package cache|installer2?|setupinformation|installshield[^\\]*|setup|uninstall)(\\|$)", re.IGNORECASE)


def _powershell(que: str, *mas: str) -> Any:
    ps = Path(os.environ.get("SystemRoot", r"C:\Windows")) / r"System32\WindowsPowerShell\v1.0\powershell.exe"
    r = subprocess.run([str(ps), "-NoProfile", "-STA", "-ExecutionPolicy", "Bypass", "-File", str(AQUI / "windows.ps1"), "-Que", que, *mas],
                       check=False, capture_output=True, timeout=600 if que == "elegir" else 180, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if not r.stdout.strip():
        raise RuntimeError(r.stderr.decode("utf-8", "replace").strip()[:300] or f"PowerShell: {r.returncode}")
    return json.loads(r.stdout.decode("utf-8-sig"))


def programas() -> list[dict[str, Any]]:
    """Los instalados, con su carpeta."""
    salida: dict[str, dict[str, Any]] = {}
    for raiz, vista in ((winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_64KEY), (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_32KEY), (winreg.HKEY_CURRENT_USER, 0)):
        try:
            base = winreg.OpenKey(raiz, DESINSTALAR, 0, winreg.KEY_READ | vista)
        except OSError:
            continue
        for i in range(winreg.QueryInfoKey(base)[0]):
            try:
                with winreg.OpenKey(base, winreg.EnumKey(base, i)) as k:
                    d = {n.lower(): v for n, v, _ in (winreg.EnumValue(k, j) for j in range(winreg.QueryInfoKey(k)[1]))}
            except OSError:
                continue
            nombre = str(d.get("displayname") or "").strip()
            if nombre and not d.get("systemcomponent") and not d.get("parentkeyname"):
                carpeta = str(d.get("installlocation") or "").strip('" ').replace("/", "\\")
                if not carpeta and (icono := str(d.get("displayicon") or "").split(",")[0].strip('" ')).lower().endswith(".exe") and "\\windows\\" not in icono.lower():
                    carpeta = str(Path(icono).parent)
                if DEL_INSTALADOR.search(carpeta):          # ahí está el instalador, no el programa: mirarla diría que nadie lo usa
                    carpeta = ""
                salida.setdefault(nombre, {"nombre": nombre, "version": str(d.get("displayversion") or ""), "quien": str(d.get("publisher") or ""), "carpeta": carpeta.rstrip("\\"),
                                           "bytes": n * 1024 if isinstance(n := d.get("estimatedsize"), int) else 0})
    return sorted(salida.values(), key=lambda p: p["nombre"].lower())


def contexto() -> dict[str, Any]:
    path = [{"nombre": "PATH", "ruta": os.path.expandvars(x).rstrip("\\")} for x in os.environ.get("PATH", "").split(";") if x.strip()]
    return _powershell("contexto") | {"programas": programas(), "path": path, "usos": ultimos_usos()}


def leer_uso(nombre: str, dato: bytes) -> dict[str, Any] | None:
    """Una entrada de UserAssist: el Explorador anota ahí, con el nombre en ROT13, cuándo se abrió cada programa."""
    if len(dato) < 68 or not (cuando := struct.unpack_from("<Q", dato, 60)[0]):
        return None
    ruta = codecs.decode(nombre, "rot13")
    for guia, variable in (("{6D809377-6AF0-444B-8957-A3773F02200E}", "ProgramW6432"), ("{7C5A40EF-A0FB-4BFC-874A-C0F2E0B9FA8E}", "ProgramFiles(x86)")):
        ruta = ruta.replace(guia, os.environ.get(variable, ""))
    return {"ruta": ruta, "cuando": cuando / 1e7 - 11644473600}


def ultimos_usos() -> list[dict[str, Any]]:
    """Cuándo abrió esta persona cada programa, desde el menú Inicio, la barra o el Explorador."""
    raiz, salida = r"Software\Microsoft\Windows\CurrentVersion\Explorer\UserAssist", []
    for guia in ("{CEBFF5CD-ACE2-4F4F-9178-9926F41749EA}", "{F4E57C4B-2036-45F0-A9AB-443BCFE33D9F}"):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"{raiz}\{guia}\Count") as k:
                salida += [u for i in range(winreg.QueryInfoKey(k)[1]) for n, v, _ in (winreg.EnumValue(k, i),) if isinstance(v, bytes) and (u := leer_uso(n, v))]
        except OSError:
            pass
    return salida


def desinstalador() -> None:
    os.startfile("ms-settings:appsfeatures")


def limitado() -> bool:
    return not ctypes.windll.shell32.IsUserAnAdmin()


def elegir(tipo: str) -> str:
    return str(_powershell("elegir", "-Tipo", tipo))


def abiertos(archivos: list[str]) -> list[str]:
    """Qué programas tienen abierto alguno de esos archivos, según el Administrador de reinicio de Windows."""
    class Proceso(ctypes.Structure):
        _fields_ = [("pid", wintypes.DWORD), ("inicio", wintypes.FILETIME), ("nombre", wintypes.WCHAR * 256), ("servicio", wintypes.WCHAR * 64),
                    ("tipo", ctypes.c_int), ("estado", wintypes.ULONG), ("sesion", wintypes.DWORD), ("reinicia", wintypes.BOOL)]

    rm, sesion, clave = ctypes.WinDLL("rstrtmgr"), wintypes.DWORD(), ctypes.create_unicode_buffer(33)
    if not archivos or rm.RmStartSession(ctypes.byref(sesion), 0, clave):
        return []
    try:
        if rm.RmRegisterResources(sesion, len(archivos), (wintypes.LPCWSTR * len(archivos))(*archivos), 0, None, 0, None):
            return []
        hacen_falta, hay, motivo, lista = wintypes.UINT(), wintypes.UINT(64), wintypes.DWORD(), (Proceso * 64)()
        if rm.RmGetList(sesion, ctypes.byref(hacen_falta), ctypes.byref(hay), lista, ctypes.byref(motivo)):
            return []
        return sorted({lista[i].nombre for i in range(hay.value)})
    finally:
        rm.RmEndSession(sesion)
