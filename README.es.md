# TuxOS

**Tu ordenador. Con Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · Español · [Nederlands](README.nl.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

Con TuxOS queremos llevar la libertad de Linux a tu ordenador. Combinamos **KDE Plasma** con una base inmutable de Debian Sid para ofrecerte un escritorio que funciona con Wayland y que puedes personalizar a tu gusto. Desde Discover puedes instalar más aplicaciones Flatpak en tu propia cuenta, mientras LUKS2 protege tu carpeta personal mediante cifrado.

Quizá ya conozcas [Tuxphone](https://tuxphone.spacefun.ch/), nuestro sistema Linux para teléfonos inteligentes. TuxOS es su equivalente para ordenadores y comparte con él tanto sus bases técnicas como la aplicación Tuxupdate. Puedes disfrutar de TuxOS por sí solo, sin necesitar un teléfono, una cuenta en línea ni un servicio en la nube.

## Descargar TuxOS

| Plataforma | Estado |
| --- | --- |
| PC Intel y AMD (64 bits, UEFI) | Release |

Si usas una versión con UKI, haz una copia de seguridad antes de reinstalar TuxOS. Si el firmware confía en el cargador shim de Debian, puedes usar Secure Boot sin registrar una clave de TuxOS. La firma del kernel no cubre el initramfs independiente ni los parámetros de arranque.

**UEFI necesario:** TuxOS solo arranca en modo UEFI. No es compatible con el arranque mediante BIOS clásico (Legacy Boot). Activa UEFI también en las máquinas virtuales, por ejemplo mediante OVMF en QEMU/KVM.

**[Descargar ISO · Sumas de verificación](https://github.com/LiohMoeller/TuxOS/releases/latest)** · [Todas las versiones](https://github.com/LiohMoeller/TuxOS/releases)

> [!WARNING]
> La instalación borra todo el disco seleccionado. Usa un disco virtual vacío. Hemos probado la instalación en QEMU con VirtIO, SATA y NVMe.

## Instalar TuxOS con el instalador gráfico

Cuando quieras instalar TuxOS, abre **Instalar TuxOS** desde el escritorio live. El instalador gráfico te acompañará paso a paso.

### 1. Elegir el idioma

Elige el idioma que prefieras. La pantalla de bienvenida te presenta TuxOS y te guía por los siguientes pasos.

![Elegir el idioma](docs/screenshots/installer-current/installer-es.png)

### 2. Configurar el teclado

Elige la distribución de tu teclado físico y prueba letras, números y caracteres especiales.

![Configurar el teclado](docs/screenshots/installer-current/keyboard.png)

### 3. Configurar la región y la hora

Selecciona tu región y zona horaria para que las fechas, los números y la hora se muestren correctamente.

![Configurar la región y la hora](docs/screenshots/installer-current/region.png)

### 4. Elegir el disco de destino

Selecciona el disco en el que quieres instalar TuxOS. Comprueba su nombre y capacidad para asegurarte de que has elegido el disco correcto. **La instalación borra todos los datos del disco seleccionado.**

![Elegir el disco de destino](docs/screenshots/installer-current/drive.png)

### 5. Crear tu cuenta

Introduce tu nombre, nombre de usuario y un nombre para el ordenador. Elige una contraseña larga y única para iniciar sesión y desbloquear tu carpeta personal cifrada con LUKS2.

![Crear tu cuenta](docs/screenshots/installer-current/account.png)

### 6. Revisar los ajustes

Dedica un momento a revisar el resumen, prestando especial atención al disco de destino. Confirma expresamente que se puede borrar todo el disco antes de iniciar la instalación.

![Revisar los ajustes](docs/screenshots/installer-current/review.png)

### 7. Instalar TuxOS

El instalador comprueba las firmas y configura el sistema. Mantén el ordenador encendido y no retires aún el medio de instalación.

![Instalar TuxOS](docs/screenshots/installer-current/installation.png)

### 8. Reiniciar

Cuando la instalación termine correctamente, reinicia el ordenador y retira el medio de instalación. Podrás iniciar sesión con tu nueva cuenta.

![Reiniciar](docs/screenshots/installer-current/complete.png)

## Primer inicio

Tras reiniciar, inicia sesión con tu nueva cuenta en Plasma Login Manager y tu escritorio KDE Plasma te dará la bienvenida.

![Inicio de sesión de Plasma](docs/screenshots/desktop-current/greeter-1.png)

Guarda la contraseña en un lugar seguro, ya que sin ella podrías perder el acceso a tus archivos. Te recomendamos conservar copias de seguridad cifradas y separadas de tus archivos importantes.

## Instalar aplicaciones

TuxOS ya incluye varias aplicaciones, como Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview y Okular. Si necesitas más, **Discover** te permite instalar y actualizar Flatpaks de Flathub, configurado para tu cuenta. Si la lista está vacía, comprueba tu conexión a Internet y vuelve a abrir Discover. También puedes usar `flatpak remotes --user` para consultar tus fuentes personales.

![Discover en el escritorio Plasma instalado](docs/screenshots/desktop-current/plasma-discover.png)

## ¿Cómo recibo actualizaciones?

Para mantener tu ordenador al día, **Tuxupdate** se ocupa del sistema y Discover gestiona las aplicaciones. A diferencia de una instalación tradicional de Debian, TuxOS actualiza su base inmutable en conjunto en lugar de actualizar paquetes individuales del sistema con apt. Gracias a las dos ranuras de sistema, puedes volver a la versión anterior disponible si lo necesitas, sin restaurar tus archivos ni ajustes personales.

![Tuxupdate – actualización del sistema](docs/screenshots/desktop-current/tuxupdate.png)

El [workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) crea imágenes con cambios relevantes, manualmente y cada lunes.

## Ayuda y licencias

Nos encantaría conocer tu experiencia con TuxOS. Si algo no funciona como esperabas, puedes [informar de un problema](https://github.com/LiohMoeller/TuxOS/issues) indicando la versión de la imagen y el mensaje de error. Recuerda eliminar tus datos personales de los registros antes de compartirlos.

[Arquitectura](docs/architecture.md) · [Seguridad](docs/security.md) · [Pruebas](docs/validation.md)

Código original bajo [GPL-3.0-or-later](LICENSE). Consulta los [créditos](branding/CREDITS) de imágenes e iconos.

Proyectos relacionados: [Tuxphone](https://tuxphone.spacefun.ch/) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)

## Para desarrolladores y testers: probar TuxOS en QEMU

[Compilaciones y pruebas](https://github.com/LiohMoeller/TuxOS/actions)

[Todas las versiones · ISO · Sumas de verificación](https://github.com/LiohMoeller/TuxOS/releases)

Nuestra VM de referencia utiliza UEFI, dos núcleos, 6 GiB de RAM y un SSD virtual vacío de 64 GiB. El tamaño mínimo depende de la imagen. Sigue la [guía de compilación](docs/build.md) para crear una imagen de prueba y verificar firmas y sumas SHA-256. Un certificado de prueba incluido no demuestra por sí solo la autenticidad.

Arranca la VM con la ISO como unidad óptica y elige **TuxOS Live**. Los cambios de la sesión live se pierden al apagar.
