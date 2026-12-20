# TuxOS

**Tu ordenador. Con Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · Español · [Nederlands](README.nl.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

Con TuxOS queremos llevar la libertad de Linux a tu ordenador. Combinamos **KDE Plasma** con una base inmutable de Debian Sid para ofrecerte un escritorio que funciona con Wayland y que puedes personalizar a tu gusto. Desde Discover puedes instalar más aplicaciones Flatpak en tu propia cuenta, mientras LUKS2 protege tu carpeta personal mediante cifrado.

Quizá ya conozcas Tuxphone, nuestro sistema Linux para teléfonos inteligentes. TuxOS es su equivalente para ordenadores y comparte con él tanto sus bases técnicas como la aplicación Tuxupdate. Puedes disfrutar de TuxOS por sí solo, sin necesitar un teléfono, una cuenta en línea ni un servicio en la nube.

## Descargar TuxOS

| Plataforma | Estado |
| --- | --- |
| PC Intel y AMD (64 bits, UEFI) | En desarrollo |

Cuando se apruebe la primera ISO, la encontrarás junto a sus sumas de comprobación en la [página de versiones](https://github.com/LiohMoeller/TuxOS/releases).

> [!WARNING]
> TuxOS está en una fase temprana de desarrollo. Aún no hay una ISO aprobada. El instalador solo acepta el disco virtual de prueba dedicado. **La instalación borra todo el disco de destino.** No uses todavía un ordenador de trabajo.

## Instalar TuxOS con el instalador gráfico

Cuando quieras instalar TuxOS, abre **Instalar TuxOS** desde el escritorio live. El instalador gráfico te acompañará paso a paso.

Estas capturas originales proceden de la [compilación 104](https://github.com/LiohMoeller/TuxOS/actions/runs/50674920732), completada correctamente. La bienvenida está en español; las demás imágenes muestran el sistema de prueba en inglés. Los datos del disco y la cuenta son ejemplos.

### 1. Elegir el idioma

Elige el idioma que prefieras. La pantalla de bienvenida te presenta TuxOS y te guía por los siguientes pasos.

![Elegir el idioma (Build 104)](docs/screenshots/installer-104/installer-es.png)

### 2. Configurar el teclado

Elige la distribución de tu teclado físico y prueba letras, números y caracteres especiales.

![Configurar el teclado (Build 104)](docs/screenshots/installer-104/keyboard.png)

### 3. Configurar la región y la hora

Selecciona tu región y zona horaria para que las fechas, los números y la hora se muestren correctamente.

![Configurar la región y la hora (Build 104)](docs/screenshots/installer-104/region.png)

### 4. Elegir el disco de destino

Para la versión de prueba actual, selecciona el SSD virtual vacío. Comprueba cuidadosamente el nombre y el tamaño del disco. **La instalación borra todos los datos del disco seleccionado.**

![Elegir el disco de destino (Build 104)](docs/screenshots/installer-104/drive.png)

### 5. Crear tu cuenta

Introduce tu nombre, nombre de usuario y un nombre para el ordenador. Elige una contraseña larga y única para iniciar sesión y desbloquear tu carpeta personal cifrada con LUKS2.

![Crear tu cuenta (Build 104)](docs/screenshots/installer-104/account.png)

### 6. Revisar los ajustes

Dedica un momento a revisar el resumen, prestando especial atención al disco de destino. Confirma expresamente que se puede borrar todo el disco antes de iniciar la instalación.

![Revisar los ajustes (Build 104)](docs/screenshots/installer-104/review.png)

### 7. Instalar TuxOS

El instalador comprueba las firmas y configura el sistema. Mantén el ordenador encendido y no retires aún el medio de instalación.

![Instalar TuxOS (Build 104)](docs/screenshots/installer-104/installation.png)

### 8. Reiniciar

Cuando la instalación termine correctamente, reinicia el ordenador y retira el medio de instalación. Podrás iniciar sesión con tu nueva cuenta.

![Reiniciar (Build 104)](docs/screenshots/installer-104/complete.png)

## Primer inicio

Tras reiniciar, inicia sesión con tu nueva cuenta en Plasma Login Manager y tu escritorio KDE Plasma te dará la bienvenida.

![Inicio de sesión de Plasma (compilación 32)](docs/screenshots/TuxOS-20261217213544-greeter.webp)

Guarda la contraseña en un lugar seguro, ya que sin ella o un método de recuperación configurado de antemano podrías perder el acceso a tus archivos. Te recomendamos conservar copias de seguridad cifradas y separadas de tus archivos importantes.

## Instalar aplicaciones

TuxOS ya incluye varias aplicaciones, como Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview y Okular. Si necesitas más, **Discover** te permite instalar y actualizar Flatpaks de Flathub, configurado para tu cuenta. Si la lista está vacía, comprueba tu conexión a Internet y vuelve a abrir Discover. También puedes usar `flatpak remotes --user` para consultar tus fuentes personales.

![Discover en el escritorio Plasma instalado (compilación 27)](docs/screenshots/TuxOS-20261217202918-desktop.webp)

## ¿Cómo recibo actualizaciones?

Para mantener tu ordenador al día, **Tuxupdate** se ocupa del sistema y Discover gestiona las aplicaciones. A diferencia de una instalación tradicional de Debian, TuxOS actualiza su base inmutable en conjunto en lugar de actualizar paquetes individuales del sistema con apt. Gracias a las dos ranuras de sistema, puedes volver a la versión anterior disponible si lo necesitas, sin restaurar tus archivos ni ajustes personales.

![Tuxupdate alpha8 – actualización del sistema (compilación 32)](docs/screenshots/TuxOS-20261217213544-tuxupdate.webp)

El [workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) crea imágenes con cambios relevantes, manualmente y cada lunes. El canal público aún no está aprobado.

## Ayuda y licencias

Nos encantaría conocer tu experiencia con TuxOS. Si algo no funciona como esperabas, puedes [informar de un problema](https://github.com/LiohMoeller/TuxOS/issues) indicando la versión de la imagen y el mensaje de error. Recuerda eliminar tus datos personales de los registros antes de compartirlos.

[Arquitectura](docs/architecture.md) · [Seguridad](docs/security.md) · [Pruebas](docs/validation.md)

Código original bajo [GPL-3.0-or-later](LICENSE). Consulta los [créditos](branding/CREDITS) de imágenes e iconos.

Proyectos relacionados: [Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)

## Para desarrolladores y testers: probar TuxOS en QEMU

[Compilaciones y pruebas](https://github.com/LiohMoeller/TuxOS/actions) · [Capturas QEMU de la compilación 32](https://github.com/LiohMoeller/TuxOS/actions/runs/50163060542)

**ISO de prueba para QEMU (AMD64):** [Compilaciones CI actuales](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml). Elige una ejecución correcta de los últimos dos días y descarga `unqualified-ci-media` en «Artifacts» (requiere iniciar sesión en GitHub). El archivo contiene la ISO y los ficheros de verificación. Los artefactos caducan tras dos días. Solo para VM QEMU de prueba aisladas; ISO no aprobada.


Nuestra VM de referencia utiliza UEFI, dos núcleos, 6 GiB de RAM y un SSD virtual vacío de 64 GiB. El tamaño mínimo depende de la imagen. Sigue la [guía de compilación](docs/build.md) para crear una imagen de prueba y verificar firmas y sumas SHA-256. Un certificado de prueba incluido no demuestra por sí solo la autenticidad.

Arranca la VM con la ISO como unidad óptica y elige la opción de probar o instalar TuxOS. Los cambios de la sesión live se pierden al apagar.

