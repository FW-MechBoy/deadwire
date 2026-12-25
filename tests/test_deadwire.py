import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

from deadwire import consola, linux, motor, terminal, textos, windows
from deadwire.ventana import Ventana

DIA = 86400
AHORA = time.time()


def contexto(**mas):
    return {"servicios": [], "procesos": [], "tareas": [], "arranque": [], "accesos": [], "compartidas": [], "conexiones": [], "roles": [], "programas": []} | mas


class LoPuedoBorrar(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.ruta = Path(self.dir.name).resolve() / "datos"
        self.ruta.mkdir()
        self.archivo = self.ruta / "a.txt"
        self.archivo.write_text("hola")
        viejo = AHORA - 200 * DIA
        os.utime(self.archivo, (viejo, viejo))

    def ver(self, **k):
        return motor.ver_ruta(str(self.ruta), contexto(**k))

    def test_sin_uso(self):
        v = self.ver()
        self.assertEqual((v["veredicto"], v["bytes"], v["archivos"]), ("si", 4, 1))

    def test_cada_uso_se_nota(self):
        orden = f'"{self.ruta}{os.sep}x.exe" -a'
        for clave, dato, esperado in (("servicios", {"nombre": "S", "ruta": orden}, "no"), ("procesos", {"pid": -1, "padre": 0, "nombre": "p", "ruta": "", "orden": orden}, "no"), ("tareas", {"nombre": "t", "ruta": orden}, "ojo"),
                                      ("arranque", {"nombre": "a", "ruta": orden}, "ojo"), ("compartidas", {"nombre": "c", "ruta": str(self.ruta.parent)}, "no")):
            with self.subTest(clave):
                self.assertEqual(self.ver(**{clave: [dato]})["veredicto"], esperado)

    def test_una_carpeta_con_nombre_parecido_no_cuenta(self):
        self.assertEqual(self.ver(servicios=[{"nombre": "S", "ruta": f"{self.ruta}2{os.sep}x.exe"}])["veredicto"], "si")

    def test_lo_abierto_no_se_borra(self):
        self.assertEqual(motor.ver_ruta(str(self.ruta), contexto(), lambda _: ["Word"])["veredicto"], "no")

    def test_documentos_y_cambios_recientes_piden_cuidado(self):
        (self.ruta / "tesis.docx").write_text("x")
        v = self.ver()
        self.assertEqual(v["veredicto"], "ojo")
        self.assertTrue({"personales", "ultimo"} <= {h[1] for h in v["hechos"]})

    def test_lo_que_no_existe_se_dice(self):
        with self.assertRaises(ValueError):
            motor.ver_ruta(str(self.ruta / "nada"), contexto())

    def test_lo_del_sistema_nunca(self):
        for r in ("C:\\", "C:\\Windows", "C:\\Windows\\System32\\drivers", "C:\\Program Files", "C:\\pagefile.sys"):
            self.assertTrue(motor.WINDOWS_NO.search(r), r)
        for r in ("C:\\Windows.old", "D:\\Juegos", "C:\\Program Files\\Algo"):
            self.assertFalse(motor.WINDOWS_NO.search(r), r)
        for r in ("/", "/usr", "/usr/bin/python3", "/etc/hosts", "/var/lib", "/var/lib/dpkg/status", "/boot/grub", "/bin/ls", "/lib/x"):
            self.assertTrue(motor.LINUX_NO.search(r), r)
        for r in ("/opt/algo", "/srv/datos", "/var/lib/algo", "/usr/local/algo", "/home/ana/fotos"):
            self.assertFalse(motor.LINUX_NO.search(r), r)
        for r in ("C:\\Users\\Ana", "C:\\Users\\Ana\\AppData\\Local", "/home/ana", "/root"):
            self.assertTrue(motor.PERSONA.search(r), r)

    def test_equipo_en_uso_y_nunca_un_si(self):
        libre = motor.ver_equipo("srv", contexto())
        k = contexto(procesos=[{"pid": 9, "padre": 0, "nombre": "sqlservr.exe", "ruta": "", "orden": ""}],
                     conexiones=[{"puerto": 1433, "local": "10.0.0.1", "remoto": "0.0.0.0", "escucha": True, "pid": 9}, {"puerto": 1433, "local": "10.0.0.1", "remoto": "10.0.0.7", "escucha": False, "pid": 9}])
        self.assertEqual((libre["veredicto"], motor.ver_equipo("srv", k)["veredicto"]), ("ojo", "no"))
        self.assertIn(("no", "usa_ahora", "sqlservr.exe", ["10.0.0.7"]), motor.ver_equipo("srv", k)["hechos"])

    def test_paquete_que_arrastra_a_otros(self):
        self.assertEqual(motor.ver_programa("libc6", contexto(), lambda _: (["todo"], True, True))["veredicto"], "no")
        self.assertEqual(motor.ver_programa("cowsay", contexto(), lambda _: ([], False, True))["veredicto"], "si")

    def test_el_servicio_puede_llamarse_distinto_que_el_paquete(self):
        k = contexto(servicios=[{"id": "ssh", "nombre": "ssh", "anda": True, "pid": 7}])
        self.assertEqual(motor.ver_programa("openssh-server", k, lambda _: ([], False, True), lambda _: {"/usr/lib/systemd/system/ssh.service"})["veredicto"], "no")

    def test_un_programa_que_se_usa_por_comando_o_hace_poco_no_queda_libre(self):
        carpeta = str(self.ruta)
        def ver(**k):
            return motor.ver_programa("X", contexto(programas=[{"nombre": "X", "carpeta": carpeta, "quien": ""}], **k), ahora=AHORA)["veredicto"]
        self.assertEqual(ver(usos=[]), "si")
        self.assertEqual(ver(usos=[], path=[{"ruta": carpeta + os.sep + "bin"}]), "ojo")
        self.assertEqual([ver(usos=[{"ruta": carpeta + os.sep + "x.exe", "cuando": AHORA - d * DIA}]) for d in (3, 200)], ["ojo", "si"])
        self.assertEqual(ver(usos=[{"ruta": "{GUIA}\\Editor.lnk", "cuando": AHORA}], accesos=[{"nombre": "Editor", "ruta": carpeta + os.sep + "x.exe"}]), "ojo")

    def test_un_programa_que_ya_no_esta(self):
        v = motor.ver_todos(contexto(usos=[], programas=[{"nombre": "X", "carpeta": "Q:\\no\\existe", "quien": "", "bytes": 9}]))[0]
        self.assertEqual((v["hechos"], v["bytes"]), ([("bien", "no_esta")], 0))

    def test_lo_que_deja_un_paquete(self):
        for archivos, esperado in (({"/boot/vmlinuz-6"}, "no"), ({"/usr/lib/modules/6/x.ko"}, "no"), ({"/usr/bin/unzip"}, "ojo"), ({"/usr/lib/x/libz.so.1"}, "ojo"), ({"/.", "/usr", "/usr/share", "/usr/share/doc", "/usr/share/doc/x"}, "ojo"), ({"/usr/share/fondos/a.png"}, "si")):
            with self.subTest(archivos):
                self.assertEqual(motor.ver_programa("x", contexto(), lambda _: ([], False, True), lambda _, a=archivos: a)["veredicto"], esperado)

    def test_la_carpeta_del_instalador_no_es_la_del_programa(self):
        for c in ("C:\\ProgramData\\Package Cache\\{4e}", "C:\\X\\Epson Scan 2\\Setup", "C:\\NVIDIA\\Installer2\\D"):
            self.assertTrue(windows.DEL_INSTALADOR.search(c), c)
        self.assertFalse(windows.DEL_INSTALADOR.search("C:\\Program Files\\Setup Factory"))

    def test_el_tablero_pone_primero_lo_mas_grande_que_se_puede_sacar(self):
        k = contexto(programas=[{"nombre": n, "carpeta": "", "quien": ""} for n in ("chico", "pedido", "grande")])
        r = motor.ver_todos(k, lambda n: (["otro"] if n == "pedido" else [], False, True), ocupa={"chico": 1, "pedido": 99, "grande": 50})
        self.assertEqual([(v["que"], v["veredicto"]) for v in r], [("grande", "si"), ("chico", "si"), ("pedido", "no")])
        for t in textos.TEXTOS.values():
            self.assertTrue(all(textos.ficha(t, v)["txt"] for v in r))

    def test_dpkg_dice_quien_pide_cada_paquete(self):
        piden, ocupa, esenciales = linux.leer_dpkg("mta\t10\tno\tii \tmail-server (= 1)\t, \ncron\t5\tno\tii \t\t, mail-server | nada, libc6 (>= 2)\nlibc6\t7\tyes\tii \t\t, \nviejo\t1\tno\trc \t\t, libc6\n")
        self.assertEqual((piden, ocupa["mta"], esenciales), ({"mta": {"cron"}, "cron": set(), "libc6": {"cron"}}, 10240, {"libc6"}))

    def test_userassist(self):
        dato = bytes(60) + int((1766000000 + 11644473600) * 1e7).to_bytes(8, "little") + bytes(4)
        self.assertEqual(windows.leer_uso("P:\\Ncc\\k.rkr", dato), {"ruta": "C:\\App\\x.exe", "cuando": 1766000000.0})
        self.assertIsNone(windows.leer_uso("n", bytes(72)))

    def test_si_no_se_pudo_averiguar_nunca_dice_que_si(self):
        self.assertEqual(motor.ver_programa("python3", contexto(), lambda _: ([], False, False))["veredicto"], "ojo")
        self.assertEqual(motor.ver_programa("python3", contexto(), lambda _: (["apt"], False, False))["veredicto"], "no")


class Textos(unittest.TestCase):
    def test_los_dos_idiomas_dicen_lo_mismo(self):
        def claves(d, antes=""):
            return {k2 for k, v in d.items() for k2 in (claves(v, f"{antes}{k}.") if isinstance(v, dict) else {(antes + k, v.count("{}"))})}
        self.assertEqual(claves(textos.TEXTOS["es"]), claves(textos.TEXTOS["en"]))


class LaVentana(unittest.TestCase):
    def test_solo_contesta_con_la_clave_y_por_la_direccion_local(self):
        equipo = type("E", (), {"t": textos.TEXTOS["es"]})()
        v = Ventana(equipo, "es", type("S", (), {"programas": staticmethod(lambda: [{"nombre": "Editor"}])}))
        s = ThreadingHTTPServer(("127.0.0.1", 0), v._pedidos())
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        base = f"http://127.0.0.1:{s.server_address[1]}/"
        self.assertIn(b"Deadwire", urllib.request.urlopen(base + v.clave + "/").read())
        self.assertEqual(json.loads(urllib.request.urlopen(base + v.clave + "/inicio").read()), {"programas": ["Editor"]})
        urllib.request.urlopen(base + v.clave + "/idioma", b'{"a": "en"}').close()
        self.assertIn(b'lang="en"', urllib.request.urlopen(base + v.clave + "/").read())
        for url, cabecera in ((base + "otra/", {}), (base + v.clave + "/", {"Host": "malo.example"})):
            with self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(urllib.request.Request(url, headers=cabecera))
            e.exception.close()


class EnLaTerminal(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "en Windows no hay head")
    def test_si_head_corta_la_salida_no_es_un_error(self):
        codigo = "import sys; from deadwire import __main__ as p; p.main = lambda: print('x\\n' * 100000) or 0; sys.exit(p.correr())"
        r = subprocess.run(["bash", "-o", "pipefail", "-c", '"$0" -c "$1" | head -1', sys.executable, codigo], capture_output=True, text=True, check=False)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "x\n", ""))

    def test_las_teclas_llegan_con_su_nombre(self):
        self.assertEqual(terminal.leer_teclas("\x1b[A\x1bOB\x1b[5~a\r\x1b"), ["arriba", "abajo", "repag", "a", "enter", "esc"])

    def test_un_nombre_no_le_puede_dar_ordenes_a_la_terminal(self):
        self.assertEqual(terminal.limpiar("a\x1b[2Jb\n名"), "a[2Jb?")

    def test_solo_manda_lo_que_cambio(self):
        p, salida = terminal.Pantalla((0, 0, 0), (20, 4)), io.StringIO()
        with contextlib.redirect_stdout(salida):
            p.escribir(1, 1, "hola", (255, 255, 255))
            p.mostrar()
            primero = salida.tell()
            p.limpiar()
            p.escribir(1, 1, "hole", (255, 255, 255))
            p.mostrar()
        self.assertLess(salida.tell() - primero, 60)
        self.assertTrue(salida.getvalue().endswith("me"))

    def consola(self, idioma="es"):
        fichas = [{"que": n, "nivel": v, "txt": "x", "bytes": b} for n, v, b in (("Uno", "si", 5 * 10**10), ("Dos", "ojo", 0), ("Tres", "no", 3000))]
        veredicto = {"que": "Uno", "nivel": "no", "titulo": "No", "txt": "x", "bytes": 5, "archivos": 1, "hechos": [{"nivel": "no", "txt": "largo " * 60, "cosas": ["a"]}], "partes": [("a", 3), ("b", 2)], "como": "x", "no_mira": "x"}
        c = consola.Consola(SimpleNamespace(t=textos.TEXTOS[idioma], tablero=lambda: fichas, borrar=lambda tipo, que: veredicto | {"que": que}), None)
        c.tarea.hilo.join()
        return c

    def test_se_dibuja_en_cualquier_tamano_y_en_los_dos_idiomas(self):
        for idioma in textos.TEXTOS:
            for medida in ((1, 1), (12, 5), (40, 14), (80, 24), (240, 70)):
                c, p = self.consola(idioma), terminal.Pantalla(consola.FONDO, medida)
                c.dibujar(p, 1.0)          # todavía leyendo
                c.avanzar()
                c.dibujar(p, 1.0)
                c.tocar("enter", 5)
                c.tarea.hilo.join()
                c.avanzar()
                c.dibujar(p, 1.0)
                self.assertEqual({len(f) for f in p.celdas}, {medida[0]})

    def test_moverse_filtrar_buscar_y_salir(self):
        c = self.consola()
        c.avanzar()
        c.tocar("fin", 5)
        self.assertEqual(c.fila, 2)
        c.tocar("f", 5)
        self.assertEqual([f["que"] for f in c.lista()], ["Uno"])
        c.tocar("esc", 5)
        for k in "/dos":
            c.tocar(k, 5)
        self.assertEqual([f["que"] for f in c.lista()], ["Dos"])
        self.assertFalse(c.tocar("q", 5))          # buscando, es una letra
        self.assertEqual(c.lista(), [])
        c.tocar("esc", 5)
        self.assertTrue(c.tocar("q", 5))

    def test_si_no_pudo_leer_lo_dice(self):
        def falla():
            raise ValueError("no_lei")
        c = consola.Consola(SimpleNamespace(t=textos.TEXTOS["es"], tablero=falla), None)
        c.tarea.hilo.join()
        c.avanzar()
        self.assertEqual(c.error, textos.TEXTOS["es"]["no_lei"])
        c.dibujar(terminal.Pantalla(consola.FONDO, (80, 24)), 1.0)


if __name__ == "__main__":
    unittest.main()
