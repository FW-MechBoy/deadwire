<p align="center"><a href="README.md"><img alt="Español" src="https://img.shields.io/badge/Espa%C3%B1ol-FF3D7F?style=for-the-badge"></a> <a href="README.en.md"><img alt="English" src="https://img.shields.io/badge/English-3A1B56?style=for-the-badge"></a></p>

<p align="center"><img src="docs/capturas/portada.es.png" alt="¿Lo puedo borrar? Quién lo usa y qué se rompe si lo borrás."></p>

<h1 align="center">Deadwire</h1>

<p align="center">
  <a href="https://github.com/FW-MechBoy/deadwire/actions/workflows/pruebas.yml"><img alt="Pruebas" src="https://github.com/FW-MechBoy/deadwire/actions/workflows/pruebas.yml/badge.svg"></a>
  <a href="https://www.python.org/downloads/"><img alt="Python 3.9+" src="https://img.shields.io/badge/Python-3.9%2B-FF3D7F"></a>
  <a href="#instalarlo-en-windows"><img alt="Windows y Linux" src="https://img.shields.io/badge/Windows%20y%20Linux-FF3D7F"></a>
  <a href="LICENSE"><img alt="Licencia MIT" src="https://img.shields.io/badge/Licencia-MIT-FF3D7F"></a>
</p>

Esa carpeta de 40 GB, ese programa que nadie recuerda haber instalado, ese servicio con nombre raro, ese servidor que «creo que no lo usa nadie». Antes de borrarlo, Deadwire sigue los cables: **quién lo está usando, qué lo necesita y qué se rompe si lo sacás**.

▶ **[Miralo funcionar en 4 minutos](https://youtu.be/b0Gx_PlJKV4)** · [Canal de YouTube](https://www.youtube.com/@mechboycloud) · Si te sirvió, dejá una ⭐ así lo encuentra más gente.

Es gratis, de código abierto y no pide cuentas ni claves. Solo lee: no borra nada, y tus datos no salen de tu máquina.

<img src="docs/capturas/tablero.es.png" alt="Tus programas como una ciudad de noche: los que se usan tienen luz y los que parecen no usarse están a oscuras">

## Qué contesta

Al abrirlo revisa todos tus programas y los muestra como una ciudad de noche. Cada edificio es un programa y su altura es lo que ocupa: con luz, se usa; a oscuras y con borde verde, parece que no. Tocá uno para ver quién lo usa. Abajo está la misma lista, con los que parecen no usarse primero. También podés preguntarle por algo puntual:

| Preguntás por | Mira |
| --- | --- |
| Una carpeta o un archivo | Programas que lo tienen abierto, servicios, tareas programadas, lo que arranca con el equipo, accesos directos, carpetas compartidas, proyectos de git sin guardar, qué cambió hace poco y qué ocupa más |
| Un programa | Lo mismo, más cuándo lo abriste por última vez, si se usa por comando y si otros programas lo necesitan |
| Un servicio | Qué servicios dependen de él, en qué puertos atiende y qué equipos están conectados ahora |
| Este equipo | Si alguien lo usa, qué ofrece a la red y quién está conectado, antes de apagarlo |

Cada cosa que encuentra es un cable: **entero**, se rompe algo; **a medias**, revisalo; **cortado**, por ahí no hay nadie.

<img src="docs/capturas/cables.es.png" alt="Un programa que no conviene sacar: lo usa un servicio y hay otros equipos conectados ahora">

## Instalarlo en Windows

1. Bajá el [ZIP](https://github.com/FW-MechBoy/deadwire/archive/refs/heads/main.zip) y extraelo completo.
2. Doble clic en `instalar.cmd`. No pide permiso de administrador: queda solo para tu usuario. Como lo bajaste de internet, Windows puede pedirte que confirmes.

No hace falta tener Python: el instalador baja el oficial de python.org (11 MB), comprueba que sea el correcto y lo usa solo para esto. Después, buscá **Deadwire** en el menú Inicio. Para sacarlo: Aplicaciones instaladas, o `instalar.cmd -Quitar`.

También queda el comando `deadwire`, para usarlo desde una terminal.

## Instalarlo en Linux

```
git clone https://github.com/FW-MechBoy/deadwire.git
sudo sh deadwire/instalar.sh
```

Después escribí `deadwire`. Con escritorio se abre en tu navegador; en un servidor, en la terminal. Usa el Python del sistema, 3.9 o más nuevo. Para sacarlo: `sudo sh /opt/deadwire/instalar.sh --quitar`.

## Probalo sin instalar

Con [Python 3.9](https://www.python.org/downloads/) o más nuevo, desde la carpeta del proyecto:

```
python -m deadwire
```

No hay bibliotecas que instalar. En Linux el comando suele ser `python3`. El idioma es el del sistema; con `--idioma es` o `--idioma en` lo elegís, y en la ventana hay un botón.

## En la terminal

```
deadwire --consola
```

La misma ciudad, a pantalla completa y por SSH. Con las flechas te movés, con ENTER seguís los cables, y con `/` buscás.

<img src="docs/capturas/consola.es.png" alt="La ciudad de Deadwire dibujada en una terminal, con la lista de programas abajo">

O preguntá algo puntual:

```
deadwire --todos
deadwire /var/www/viejo
deadwire --programa postgresql
deadwire --servicio nginx
deadwire --equipo
```

Sirve en un guion: termina con 0 si parece que nadie lo usa, 1 si hay que revisarlo, 2 si algo depende de eso y 3 si no pudo averiguarlo.

<img src="docs/capturas/terminal.es.png" alt="Deadwire en la terminal de un servidor Linux: tres paquetes sin uso, y postgresql con equipos conectados">

Se probó en Windows 11, Ubuntu 26.04, Debian 12, Fedora 42, Rocky 9 y Arch.

## Ante la duda, no dice que sí

Si una consulta falla o falta un dato, contesta «revisalo», nunca «parece que nadie lo usa». Aun así, hay cosas que no puede ver:

- **Otros equipos** que usan una carpeta o un servicio de vez en cuando, si no están conectados en este momento.
- **Rutas guardadas dentro de la configuración** de un programa.
- **El uso que Windows no anota:** registra lo que abrís desde el menú Inicio, la barra o el Explorador, no siempre lo que se abre con un archivo.
- **Lo de otros usuarios:** sin permiso de administrador o `sudo` ve menos, y lo avisa.

Por eso no borra nada. Un programa sacalo con su desinstalador; una carpeta importante, primero movela o cambiale el nombre unos días.

## Desarrollo

La estructura, las pruebas y las reglas están en [docs/desarrollo.md](docs/desarrollo.md).

## Quién lo hizo

[FW-MechBoy](https://github.com/FW-MechBoy). Si te sirvió o encontraste un error, escribime por [LinkedIn](https://www.linkedin.com/in/landradeit).

## Licencia

Gratis para cualquier uso, también en tu trabajo: [MIT](LICENSE).
