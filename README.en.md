<p align="center"><a href="README.md"><img alt="Español" src="https://img.shields.io/badge/Espa%C3%B1ol-3A1B56?style=for-the-badge"></a> <a href="README.en.md"><img alt="English" src="https://img.shields.io/badge/English-FF3D7F?style=for-the-badge"></a></p>

<p align="center"><img src="docs/capturas/portada.en.png" alt="Can I delete this? Who uses it, and what breaks if you do."></p>

<h1 align="center">Deadwire</h1>

<p align="center">
  <a href="https://github.com/FW-MechBoy/deadwire/actions/workflows/pruebas.yml"><img alt="Tests" src="https://github.com/FW-MechBoy/deadwire/actions/workflows/pruebas.yml/badge.svg"></a>
  <a href="https://www.python.org/downloads/"><img alt="Python 3.9+" src="https://img.shields.io/badge/Python-3.9%2B-FF3D7F"></a>
  <a href="#install-it-on-windows"><img alt="Windows and Linux" src="https://img.shields.io/badge/Windows%20and%20Linux-FF3D7F"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/License-MIT-FF3D7F"></a>
</p>

That 40 GB folder, that program nobody remembers installing, that service with an odd name, that server that "I think nobody uses". Before you delete it, Deadwire traces the wires: **who is using it, what needs it, and what breaks if you remove it**.

▶ **[Watch it work in 4 minutes](https://youtu.be/HutyYFJRl_M)** · [YouTube channel](https://www.youtube.com/@mechboycloud) · If it helped you, leave a ⭐ so more people can find it.

It is free, open source, and needs no accounts or keys. It only reads: it deletes nothing, and your data never leaves your machine.

<img src="docs/capturas/tablero.en.png" alt="Your programs as a city at night: the ones in use are lit and the ones that look unused are dark">

## What it answers

When you open it, it checks all your programs and shows them as a city at night. Each building is a program and its height is how much space it takes: lit means in use; dark with a green outline means it looks unused. Click one to see who uses it. The same list is below, with the ones that look unused first. You can also ask about one thing:

| You ask about | It looks at |
| --- | --- |
| A folder or a file | Programs that have it open, services, scheduled tasks, what starts with the computer, shortcuts, shared folders, git projects with unsaved work, what changed recently and what takes the most space |
| A program | The same, plus when you last opened it, whether it is used from commands, and whether other programs need it |
| A service | Which services depend on it, which ports it listens on, and which computers are connected right now |
| This computer | Whether anyone uses it, what it offers to the network and who is connected, before you shut it down |

Everything it finds is a wire: **whole**, something breaks; **half**, check it; **cut**, there is nobody there.

<img src="docs/capturas/cables.en.png" alt="A program you should not remove: a service uses it and other computers are connected right now">

## Install it on Windows

1. Download the [ZIP](https://github.com/FW-MechBoy/deadwire/archive/refs/heads/main.zip) and extract all of it.
2. Double-click `instalar.cmd`. It doesn't ask for administrator permission: it installs for your user only. Since you downloaded it from the internet, Windows may ask you to confirm.

You don't need Python: the installer downloads the official one from python.org (11 MB), checks that it is the right file and uses it only for this. Then search for **Deadwire** in the Start menu. To remove it: Installed apps, or `instalar.cmd -Quitar`.

You also get the `deadwire` command, to use it from a terminal.

## Install it on Linux

```
git clone https://github.com/FW-MechBoy/deadwire.git
sudo sh deadwire/instalar.sh
```

Then type `deadwire`. On a desktop it opens in your browser; on a server, in the terminal. It uses the system Python, 3.9 or newer. To remove it: `sudo sh /opt/deadwire/instalar.sh --remove`.

## Try it without installing

With [Python 3.9](https://www.python.org/downloads/) or newer, from the project folder:

```
python -m deadwire
```

There are no libraries to install. On Linux the command is usually `python3`. It uses the system language; choose with `--lang es` or `--lang en`, and the window has a button for it.

## In the terminal

```
deadwire --console
```

The same city, full screen and over SSH. Move with the arrows, trace the wires with ENTER, and search with `/`.

<img src="docs/capturas/consola.en.png" alt="The Deadwire city drawn in a terminal, with the list of programs below">

Or ask directly:

```
deadwire --all
deadwire /var/www/old
deadwire --program postgresql
deadwire --service nginx
deadwire --machine
```

It works in scripts: it exits with 0 if it looks unused, 1 if you should check it, 2 if something depends on it, and 3 if it couldn't find out.

<img src="docs/capturas/terminal.en.png" alt="Deadwire in the terminal of a Linux server: three unused packages, and postgresql with computers connected">

Tested on Windows 11, Ubuntu 26.04, Debian 12, Fedora 42, Rocky 9 and Arch.

## When in doubt, it doesn't say yes

If a query fails or something is missing, it answers "check it", never "it looks unused". Even so, there are things it can't see:

- **Other computers** that use a folder or a service now and then, if they are not connected at that moment.
- **Paths stored inside the settings** of a program.
- **Use that Windows doesn't record:** it keeps what you open from the Start menu, the taskbar or Explorer, not always what opens through a file.
- **What belongs to other users:** without administrator permission or `sudo` it sees less, and it tells you so.

That is why it deletes nothing. Remove a program with its uninstaller; for an important folder, move or rename it for a few days first.

## Development

The structure, the tests and the rules are in [docs/desarrollo.md](docs/desarrollo.md), in Spanish.

## Who made it

[FW-MechBoy](https://github.com/FW-MechBoy). If it helped you or you found a bug, message me on [LinkedIn](https://www.linkedin.com/in/landradeit).

## License

Free for any use, including at work: [MIT](LICENSE).
