# TuxOS

**Tu ordenador. Con Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português](README.pt-BR.md) · [日本語](README.ja.md)

TuxOS es un sistema operativo Linux moderno para ordenadores y portátiles AMD64. Combina la actualidad de Debian Sid con KDE Plasma 6 y Wayland. dm-verity verifica la integridad del sistema base de solo lectura. Instala aplicaciones Flatpak con Discover; Tuxupdate gestiona las actualizaciones del sistema. TuxOS es la versión de escritorio hermana de Tuxphone y comparte sus bases técnicas. No requiere teléfono, cuenta en línea ni servicios en la nube.

> **Estado del desarrollo:** Alfa técnica: el arranque en vivo, la instalación, el reinicio, el inicio de sesión, Discover, la actualización y el retorno a la versión anterior se han probado con éxito en QEMU. No hay una ISO aprobada. El instalador solo acepta el disco de prueba dedicado; el canal de producción y el hardware físico no están validados. No utilices estas imágenes en un ordenador de trabajo. [Resultados de las pruebas](https://github.com/LiohMoeller/TuxOS/actions/runs/49836977307) · [Código fuente](https://github.com/LiohMoeller/TuxOS)

[Sitio del proyecto](https://liohmoeller.github.io/TuxOS/es/) · [Resultados de las pruebas / QEMU](docs/validation.md)

## Capturas reales de QEMU

![Instalador anterior · Bienvenida](docs/screenshots/TuxOS-20261216134600-es.png)

*Las capturas muestran una fase anterior del desarrollo, no el nuevo instalador.*

[Instalador anterior · Instalación completada](docs/screenshots/TuxOS-20261216140152-installed.png) · [Inicio de sesión Plasma tras arrancar desde el SSD virtual](docs/screenshots/TuxOS-20261216144024-greeter.png)

## Instalación

La máquina virtual de referencia usa UEFI, dos núcleos, 6 GiB de RAM y un disco vacío de 64 GiB. El mínimo depende de la imagen. La [guía de compilación](docs/build.md) explica cómo comparar la huella del certificado con una fuente independiente y verificar la firma de SHA256SUMS y cada archivo. El certificado de prueba adjunto por sí solo no garantiza el origen.

Arranca la ISO como disco óptico virtual. Para futuras imágenes híbridas aprobadas, graba la imagen completa con KDE ISO Image Writer en una memoria USB vacía. Comprueba modelo y capacidad. Se perderá todo su contenido.

La sesión en vivo descarta los cambios al apagarse. Abre **Instalar TuxOS**, elige el idioma, prueba el teclado y revisa la región y la zona horaria. Selecciona un disco vacío, crea tu cuenta y revisa las particiones. La confirmación autoriza el borrado del disco completo. No se admite arranque dual. Retira el medio al reiniciar tras una instalación correcta.

## Aplicaciones y cifrado

Se incluyen Dolphin, Konsole, Kate, Discover y Firefox de Sid. Flathub se configura por usuario con datos locales. Descargar aplicaciones requiere Internet. Comprueba el origen con `flatpak remotes --user`. Se respeta su eliminación voluntaria tras la primera configuración.

El primer usuario dispone de sudo. systemd-homed gestiona una carpeta personal LUKS2 por usuario. Usa `homectl passwd` para cambiar la contraseña y `sudo homectl create NOMBRE --storage=luks --fs-type=ext4` para añadir una cuenta tras verificar el espacio. La gestión de cuentas de Plasma requiere más pruebas. Bloquear la pantalla puede dejar los datos accesibles. Cierra la sesión y comprueba `homectl inspect NOMBRE`. Guarda una copia cifrada. Perder la contraseña sin un método de recuperación puede impedir el acceso para siempre.

## Actualizaciones y recuperación

Utiliza Tuxupdate y evita actualizar con apt. Dos espacios alojan /usr y sus árboles de verificación. El núcleo firmado selecciona la versión. Tras una actualización, la entrada anterior de systemd-boot está prevista para volver al sistema previo sin revertir los archivos personales ni los ajustes persistentes. El canal público y la recuperación automática siguen pendientes de validación.

Intel, AMD, Mesa, controladores NVIDIA libres, wifi, audio e impresión necesitan pruebas físicas. No se incluyen módulos NVIDIA privativos. Las claves Secure Boot de fábrica no reconocen el certificado de prueba. Consulta [seguridad](docs/security.md) para los datos externos a la carpeta personal, [arquitectura](docs/architecture.md) y [compilación y pruebas de los lunes](docs/build.md).

Código original bajo [GPL-3.0-or-later](LICENSE). Se mantienen las licencias de terceros. [Créditos](branding/CREDITS) para NASA, VibeOS y Tux de Larry Ewing.

## Proyectos relacionados

[Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate) · [Colaborar](https://github.com/LiohMoeller/TuxOS/issues)
