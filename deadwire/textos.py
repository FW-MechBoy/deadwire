"""Todo lo que se lee, en los dos idiomas. Una prueba falla si a uno le falta algo."""
from __future__ import annotations

import ctypes
import os
import re
from typing import Any


def idioma_del_sistema() -> str:
    """Español si el sistema está en español; si no, inglés."""
    if os.name == "nt":
        return "es" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x0A else "en"
    return "es" if next((v for k in ("LC_ALL", "LC_MESSAGES", "LANG") if (v := os.environ.get(k))), "").startswith("es") else "en"


TEXTOS: dict[str, dict[str, Any]] = {
    "es": {
        "mas": "y {} más",
        "error": "No se pudo: {}", "no_lei": "No pude ver qué está en uso en este equipo, así que no puedo contestar.", "no_existe": "No encuentro «{}» en este equipo.", "no_servicio": "No hay un servicio llamado «{}».", "no_programa": "No hay un programa instalado llamado «{}».",
        "veredictos": {"no": "No lo borres", "ojo": "Con cuidado", "si": "Nadie lo usa"},
        "veredictos_txt": {"no": "Algo depende de esto.", "ojo": "Se puede, pero antes mirá lo marcado.", "si": "No encontré nada que lo use en este equipo."},
        "veredictos_equipo": {"no": "No lo apagues", "ojo": "Todavía no", "si": ""}, "veredictos_equipo_txt": {"no": "Hay otros que lo están usando.", "ojo": "Ahora no lo usa nadie, pero una mirada no alcanza.", "si": ""},
        "veredictos_uso": {"no": "No lo saques", "ojo": "Con cuidado", "si": "Parece que nadie lo usa"},
        "h": {"de_usuario": "Es la carpeta personal de un usuario: acá están sus archivos y la configuración de sus programas.", "del_sistema": "Es del sistema: sin esto, el equipo puede no arrancar.", "de_programa": "Es de «{}». Si no lo querés, desinstalalo: borrar la carpeta lo deja roto.", "de_paquete": "Es del paquete «{}». Si no lo querés, desinstalalo.",
              "tiene_programas": "Adentro hay programas instalados: {}.", "u_servicio": "Lo usan estos servicios: {}.", "u_abierto": "Está abierto ahora por: {}.", "u_tarea": "Lo usan tareas programadas: {}.", "u_arranque": "Arranca con el equipo: {}.",
              "u_compartida": "Está compartida en la red como: {}.", "u_acceso": "Hay accesos directos que apuntan acá: {}.", "se_rehace": "Es un guardado temporal: se vuelve a crear solo cuando hace falta.", "datos": "Hay bases de datos, discos virtuales o backups: {}.",
              "personales": "Hay {} fotos, videos o documentos. Fijate que tengas copia.", "git": "Hay proyectos con cambios que solo están acá: {}.", "ultimo": "Lo último que cambió adentro fue hace {} días.", "incompleto": "No pude mirar todo: es muy grande o falta permiso.",
              "es": "{}", "de": "Lo hizo {}.", "servicio_sistema": "Es parte del sistema.", "dependen": "Sin este se paran: {}.", "anda": "Está funcionando ahora.", "parado": "Está detenido.", "arranca_solo": "Arranca solo con el equipo.",
              "conectados": "Hay otros equipos conectados ahora: {}.", "atiende": "Espera conexiones en los puertos {}.", "esencial": "El sistema lo marca como esencial.", "arrastra": "Si lo sacás, también se van: {}.", "no_esta": "Su carpeta ya no existe: quedó anotado en Windows, pero el programa no está.", "es_lista": "Solo agrupa otros paquetes: al sacarlo, el sistema puede dar por sobrantes a los que trajo.", "en_path": "Se usa por comando: lo pueden usar comandos, guiones y otros programas.", "lo_abriste": "Lo abriste por última vez hace {} días.", "sin_abrir": "No hay registro de que lo hayas abierto desde el menú Inicio, la barra o el Explorador. Abrir un archivo con él no siempre queda anotado.", "no_se_supo": "No pude averiguar todo lo que depende de este paquete.", "no_arrastra": "Ningún otro paquete lo necesita.",
              "compartido": "Es una pieza que usan otros programas, aunque no digan cuáles.", "sin_carpeta": "No dice dónde está instalado, así que no pude ver quién lo usa.", "usa_ahora": "{} atiende a: {}.", "roles": "Cumple estos papeles en la red: {}.",
              "comparte": "Comparte carpetas: {}.", "nadie_ahora": "En este momento no hay otros equipos conectados.", "una_mirada": "Es una foto de ahora. Repetila en otro horario y a fin de mes antes de apagarlo."},
        "ultimo_hoy": "Algo adentro cambió hoy.", "abriste_hoy": "Lo abriste hoy",
        "como": {"nada": "", "papelera": "Mandalo a la papelera y esperá unos días antes de vaciarla.", "desinstalar": "Sacalo desde el desinstalador, no borrando la carpeta.", "parar": "Primero detenelo unos días. Si nadie se queja, recién ahí sacalo.", "apagar": "Primero desconectalo de la red unos días, sin apagarlo."},
        "como_linux": {"papelera": "Movelo a otra carpeta y esperá unos días antes de borrarlo."},
        "sin_admin": "Sin permisos de administrador, tampoco veo todo lo que usan otros usuarios.",
        "no_mira": "No mira otros equipos ni programas que guarden esta ruta en su propia configuración.",
        "ayuda": {"que": "Quién usa algo y qué se rompe si lo borrás. Sin opciones, abre la ventana. Solo lee: no borra nada.", "cosa": "una carpeta, un archivo, un programa o un servicio", "programa": "es el nombre de un programa", "servicio": "es el nombre de un servicio", "equipo": "si se puede apagar este equipo", "todos": "revisa todos los programas instalados", "consola": "la ciudad y los cables, en la terminal", "idioma": "es o en"},
        "corto": {"u_servicio": "Tiene un servicio", "u_abierto": "Está abierto", "u_tarea": "Lo usa una tarea", "u_arranque": "Arranca solo", "u_compartida": "Está en la red", "conectados": "Hay equipos conectados", "atiende": "Espera conexiones", "esencial": "Es del sistema", "arrastra": "Lo piden otros", "no_se_supo": "Falta averiguar",
                  "compartido": "Lo usan otros programas", "sin_carpeta": "No dice dónde está", "en_path": "Se usa por comando", "lo_abriste": "Lo abriste hace {} días", "no_esta": "Ya no está instalado", "es_lista": "Agrupa otros paquetes", "sin_abrir": "Sin uso registrado", "no_arrastra": "Nadie lo pide"},
        "ui": {"lema": "¿Lo puedo borrar?", "txt": "Cada edificio es un programa tuyo, y su altura es lo que ocupa. Los que están a oscuras parecen no usarse.", "hecho": "Gratis y de código abierto, hecho por FW-MechBoy.", "solo_lee": "Solo lee: no borra nada, y tus datos no salen de esta máquina.",
               "tipos": {"ruta": "Carpeta o archivo", "programa": "Programa", "servicio": "Servicio", "equipo": "Este equipo"}, "ph_ruta": "Pegá la ruta acá", "ph_programa": "Nombre del programa", "ph_servicio": "Nombre del servicio", "carpeta": "Elegir carpeta", "archivo": "Elegir archivo",
               "fijarse": "Seguir los cables", "fijarse_equipo": "¿Lo puedo apagar?", "mirando": "Siguiendo los cables", "ocupa": "Ocupa", "archivos": "archivos", "cerrado": "El programa se cerró. Volvé a abrirlo.", "cable": {"no": "Se rompe", "ojo": "Revisalo", "bien": "Libre"}, "sin_cables": "Ningún cable conectado.", "leyendo": "Revisando todos los programas", "libres": "{} programas parecen no usarse.", "sin_libres": "No encontré programas sin uso.", "recuperas": "Si los sacás, recuperás unos {}.", "todos": "Todos",
               "filtro": {"si": "Sin uso a la vista", "ojo": "Revisalos", "no": "No los saques"}, "ver_mas": "Ver los {} que faltan", "desinstalador": "Abrir el desinstalador de Windows", "adentro": "Lo que más ocupa", "ver_lista": "Ver los {}"},
        "consola": {"hecho": "Hecho por FW-MechBoy", "nada": "Ninguno coincide.", "buscar": "Buscar", "otra": "Carpeta, archivo o servicio («equipo» para este)",
                    "teclas": [("↑↓", "moverse"), ("ENTER", "seguir los cables"), ("/", "buscar"), ("F", "filtrar"), ("O", "otra cosa"), ("Q", "salir")], "teclas_ver": [("ESC", "volver"), ("↑↓", "moverse"), ("O", "otra cosa"), ("Q", "salir")],
                    "abriendo": "Abriendo el navegador. Si no se abre en 20 segundos, sigo acá.", "que": "Carpeta, programa o servicio (ENTER para salir)", "equipo": "Escribí «equipo» para saber si podés apagar este."},
    },
    "en": {
        "mas": "and {} more",
        "error": "It failed: {}", "no_lei": "I could not see what is in use on this computer, so I can't answer.", "no_existe": "I can't find “{}” on this computer.", "no_servicio": "There is no service called “{}”.", "no_programa": "There is no installed program called “{}”.",
        "veredictos": {"no": "Don't delete it", "ojo": "Careful", "si": "Nobody uses it"},
        "veredictos_txt": {"no": "Something depends on this.", "ojo": "You can, but check the marked items first.", "si": "I found nothing using it on this computer."},
        "veredictos_equipo": {"no": "Don't turn it off", "ojo": "Not yet", "si": ""}, "veredictos_equipo_txt": {"no": "Others are using it.", "ojo": "Nobody is using it right now, but one look is not enough.", "si": ""},
        "veredictos_uso": {"no": "Don't remove it", "ojo": "Careful", "si": "It looks unused"},
        "h": {"de_usuario": "It is a user's personal folder: their files and program settings are here.", "del_sistema": "It belongs to the system: without it, the computer may not start.", "de_programa": "It belongs to “{}”. If you don't want it, uninstall it: deleting the folder breaks it.", "de_paquete": "It belongs to the “{}” package. If you don't want it, uninstall it.",
              "tiene_programas": "There are installed programs inside: {}.", "u_servicio": "Used by these services: {}.", "u_abierto": "Open right now in: {}.", "u_tarea": "Used by scheduled tasks: {}.", "u_arranque": "Starts with the computer: {}.",
              "u_compartida": "Shared on the network as: {}.", "u_acceso": "Shortcuts point here: {}.", "se_rehace": "It is a cache: it gets recreated when needed.", "datos": "It holds databases, virtual disks or backups: {}.",
              "personales": "It holds {} photos, videos or documents. Make sure you have a copy.", "git": "Projects with changes that exist only here: {}.", "ultimo": "The last change inside was {} days ago.", "incompleto": "I could not look at everything: it is too big or access is denied.",
              "es": "{}", "de": "Made by {}.", "servicio_sistema": "It is part of the system.", "dependen": "These stop without it: {}.", "anda": "It is running right now.", "parado": "It is stopped.", "arranca_solo": "It starts with the computer.",
              "conectados": "Other computers are connected right now: {}.", "atiende": "It listens on ports {}.", "esencial": "The system marks it as essential.", "arrastra": "Removing it also removes: {}.", "no_esta": "Its folder is gone: Windows still lists it, but the program is not there.", "es_lista": "It only groups other packages: if you remove it, the system may treat the ones it brought as leftovers.", "en_path": "It is used from commands: commands, scripts and other programs may use it.", "lo_abriste": "You last opened it {} days ago.", "sin_abrir": "There is no record of you opening it from the Start menu, the taskbar or Explorer. Opening a file with it is not always recorded.", "no_se_supo": "I could not find out everything that depends on this package.", "no_arrastra": "No other package needs it.",
              "compartido": "It is a component other programs use, even if they don't say which.", "sin_carpeta": "It doesn't say where it is installed, so I could not see who uses it.", "usa_ahora": "{} is serving: {}.", "roles": "It has these roles on the network: {}.",
              "comparte": "It shares folders: {}.", "nadie_ahora": "No other computers are connected right now.", "una_mirada": "This is a snapshot. Repeat it at another time and at month end before turning it off."},
        "ultimo_hoy": "Something inside changed today.", "abriste_hoy": "Opened today",
        "como": {"nada": "", "papelera": "Send it to the recycle bin and wait a few days before emptying it.", "desinstalar": "Remove it with its uninstaller, not by deleting the folder.", "parar": "Stop it for a few days first. If nobody complains, then remove it.", "apagar": "First unplug it from the network for a few days, without turning it off."},
        "como_linux": {"papelera": "Move it to another folder and wait a few days before deleting it."},
        "sin_admin": "Without administrator rights, I can't see everything other users have in use either.",
        "no_mira": "It does not check other computers, or programs that keep this path in their own settings.",
        "ayuda": {"que": "Who uses something and what breaks if you delete it. With no options it opens the window. Read-only: it never deletes anything.", "cosa": "a folder, file, program or service", "programa": "it is a program name", "servicio": "it is a service name", "equipo": "whether this computer can be turned off", "todos": "checks every installed program", "consola": "the city and the wires, in the terminal", "idioma": "es or en"},
        "corto": {"u_servicio": "Runs a service", "u_abierto": "Open now", "u_tarea": "Used by a task", "u_arranque": "Starts on its own", "u_compartida": "On the network", "conectados": "Computers connected", "atiende": "Waits for connections", "esencial": "Part of the system", "arrastra": "Others need it", "no_se_supo": "Not checked yet",
                  "compartido": "Other programs use it", "sin_carpeta": "Unknown location", "en_path": "Used from commands", "lo_abriste": "Opened {} days ago", "no_esta": "No longer installed", "es_lista": "Groups other packages", "sin_abrir": "No recorded use", "no_arrastra": "Nobody needs it"},
        "ui": {"lema": "Can I delete this?", "txt": "Each building is one of your programs, and its height is how much space it takes. The dark ones look unused.", "hecho": "Free and open source, made by FW-MechBoy.", "solo_lee": "Read-only: it deletes nothing, and your data never leaves this machine.",
               "tipos": {"ruta": "Folder or file", "programa": "Program", "servicio": "Service", "equipo": "This computer"}, "ph_ruta": "Paste the path here", "ph_programa": "Program name", "ph_servicio": "Service name", "carpeta": "Choose folder", "archivo": "Choose file",
               "fijarse": "Trace the wires", "fijarse_equipo": "Can I turn it off?", "mirando": "Tracing the wires", "ocupa": "Takes", "archivos": "files", "cerrado": "The program was closed. Open it again.", "cable": {"no": "Breaks", "ojo": "Check it", "bien": "Clear"}, "sin_cables": "No wires connected.", "leyendo": "Checking every program", "libres": "{} programs look unused.", "sin_libres": "I found no unused programs.", "recuperas": "Remove them and you get back about {}.", "todos": "All",
               "filtro": {"si": "Look unused", "ojo": "Check them", "no": "Keep them"}, "ver_mas": "Show the other {}", "desinstalador": "Open the Windows uninstaller", "adentro": "What takes the most space", "ver_lista": "Show all {}"},
        "consola": {"hecho": "Made by FW-MechBoy", "nada": "Nothing matches.", "buscar": "Search", "otra": "Folder, file or service (“machine” for this one)",
                    "teclas": [("↑↓", "move"), ("ENTER", "trace the wires"), ("/", "search"), ("F", "filter"), ("O", "something else"), ("Q", "quit")], "teclas_ver": [("ESC", "back"), ("↑↓", "move"), ("O", "something else"), ("Q", "quit")],
                    "abriendo": "Opening the browser. If it does not open in 20 seconds, I will continue here.", "que": "Folder, program or service (ENTER to quit)", "equipo": "Type “machine” to see if you can turn this one off."},
    },
}


def lista(t: dict[str, Any], cosas: list[str], hasta: int = 4) -> str:
    cosas = [str(c) for c in cosas]
    return ", ".join(cosas[:hasta]) + (" " + t["mas"].format(len(cosas) - hasta) if len(cosas) > hasta else "")


def decir(t: dict[str, Any], e: Exception) -> str:
    clave, *datos = e.args or ("",)
    return t[clave].format(*datos) if isinstance(clave, str) and clave in t else t["error"].format(e)


def _dias(t: dict[str, Any], clave: str, datos: list[Any], frase: str) -> str:
    if clave in ("ultimo", "lo_abriste") and datos[0] == 0:
        return str(t["ultimo_hoy"] if clave == "ultimo" else t["abriste_hoy"])
    texto = frase.format(*(lista(t, a) if isinstance(a, list) else a for a in datos))
    return re.sub(r"\b1 (día|day)s\b", r"1 \1", texto) if clave in ("ultimo", "lo_abriste") else texto


def ficha(t: dict[str, Any], v: dict[str, Any]) -> dict[str, Any]:
    """Una llave del tablero: lo que más pesa para decidir, en dos o tres palabras."""
    pesa = {"no": "no", "ojo": "ojo", "si": "bien"}[v["veredicto"]]
    h = next((h for h in v["hechos"] if h[0] == pesa), None)
    return {"que": v["que"], "nivel": v["veredicto"], "bytes": v["bytes"], "txt": _dias(t, h[1], list(h[2:]), t["corto"][h[1]]) if h else ""}


def veredicto(t: dict[str, Any], v: dict[str, Any], windows: bool, limitado: bool = False) -> dict[str, Any]:
    hechos = []
    for nivel, clave, *mas in v["hechos"]:
        texto = _dias(t, clave, mas, t["h"][clave])
        hechos.append({"nivel": nivel, "txt": texto, "cosas": next((a for a in mas if isinstance(a, list) and len(a) > 4), [])})
    titulos = {"equipo": "veredictos_equipo", "programa": "veredictos_uso", "servicio": "veredictos_uso"}.get(v["tipo"], "veredictos")
    como = t["como"][v["como"]] if windows else t["como_linux"].get(v["como"], t["como"][v["como"]])
    return {"nivel": v["veredicto"], "titulo": t[titulos][v["veredicto"]], "txt": t["veredictos_equipo_txt" if v["tipo"] == "equipo" else "veredictos_txt"][v["veredicto"]], "que": v["que"], "bytes": v.get("bytes"), "archivos": v.get("archivos"), "partes": v.get("partes") or [], "tipo": v["tipo"],
            "hechos": hechos, "como": como, "no_mira": t["no_mira"] + (" " + t["sin_admin"] if limitado else "")}
