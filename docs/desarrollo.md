# Desarrollo

## Estructura

| Archivo | Qué hace |
| --- | --- |
| `deadwire/__main__.py` | El comando y la salida por terminal |
| `deadwire/consola.py` | La ciudad y los cables a pantalla completa en la terminal |
| `deadwire/terminal.py` | Lo que dibuja en la terminal y lee el teclado, en Windows y en Linux |
| `deadwire/motor.py` | Las reglas. No lee el equipo: trabaja con lo que le pasan, y así se prueba |
| `deadwire/windows.py`, `windows.ps1` | Lee qué hay instalado y qué está en uso en Windows |
| `deadwire/linux.py` | Lo mismo en Linux, con `dpkg`, `rpm` o `pacman` |
| `deadwire/ventana.py`, `pagina.html` | La ventana: la sirve la propia máquina, solo para sí misma y con una clave al azar, y se abre en Edge o Chrome |
| `deadwire/textos.py` | Todo lo que se lee, en español e inglés |
| `deadwire.cmd` | Abre la ventana en Windows sin instalar |
| `instalar.cmd`, `instalar.ps1` | El instalador de Windows. Para cambiar de Python hay que actualizar la dirección y la huella SHA-256 |
| `instalar.sh` | El instalador de Linux |
| `tests/` | Pruebas con datos inventados |
| `docs/fuentes/capturas.py` | Genera las imágenes de `docs/capturas` con un equipo inventado |

## Pruebas

```
python -m unittest
pip install ruff==0.17.8
ruff check .
```

GitHub las corre en Windows y en Linux en cada cambio, junto con el programa leyendo la máquina de verdad, el instalador de los dos sistemas y cuatro distribuciones: Fedora, Rocky, Arch y Debian.

## Reglas

1. Solo lee. Nunca borra ni desinstala nada.
2. Si una consulta falla o falta un dato, la respuesta es «revisalo». Una consulta que falló no es un «nadie lo usa».
3. La ciudad usa las mismas reglas que una consulta de a uno.
4. Ningún dato sale de la máquina, y la página no carga nada de internet.
5. Solo se usa la biblioteca estándar de Python.
6. Todo texto nuevo va en los dos idiomas de `textos.py`. Una prueba falla si falta alguno.
