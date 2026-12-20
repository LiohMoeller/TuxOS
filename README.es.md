# TuxOS

**Tu ordenador. Con Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · Español · [Nederlands](README.nl.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

Con TuxOS queremos llevar la libertad de Linux a tu ordenador. Combinamos **KDE Plasma** con una base inmutable de Debian Sid para ofrecerte un escritorio que funciona con Wayland y que puedes personalizar a tu gusto. Desde Discover puedes instalar más aplicaciones Flatpak en tu propia cuenta, mientras LUKS2 protege tu carpeta personal mediante cifrado.

Quizá ya conozcas Tuxphone, nuestro sistema Linux para teléfonos inteligentes. TuxOS es su equivalente para ordenadores y comparte con él tanto sus bases técnicas como la aplicación Tuxupdate. Puedes disfrutar de TuxOS por sí solo, sin necesitar un teléfono, una cuenta en línea ni un servicio en la nube.

## Ordenadores e imágenes

| Plataforma | Estado |
| --- | --- |
| PC Intel y AMD (64 bits, UEFI) | En desarrollo |
| QEMU (AMD64, UEFI) | Probado en máquina virtual |

> [!WARNING]
> TuxOS está en una fase temprana de desarrollo. Aún no hay una ISO aprobada. El instalador solo acepta el disco virtual de prueba dedicado. **La instalación borra todo el disco de destino.** No uses todavía un ordenador de trabajo.

[Compilaciones y pruebas](https://github.com/LiohMoeller/TuxOS/actions) · [Capturas QEMU de la compilación 32](https://github.com/LiohMoeller/TuxOS/actions/runs/50163060542)

**ISO de prueba para QEMU (AMD64):** [Compilaciones CI actuales](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) · [Compilación 35 probada](https://github.com/LiohMoeller/TuxOS/actions/runs/50261124669). Elige una ejecución correcta de los últimos dos días y descarga `unqualified-ci-media` en «Artifacts» (requiere iniciar sesión en GitHub). El archivo contiene la ISO y los ficheros de verificación. Los artefactos caducan tras dos días. Solo para VM QEMU de prueba aisladas; ISO no aprobada.

## Probar TuxOS en QEMU

Nuestra VM de referencia utiliza UEFI, dos núcleos, 6 GiB de RAM y un SSD virtual vacío de 64 GiB. El tamaño mínimo depende de la imagen. Sigue la [guía de compilación](docs/build.md) para crear una imagen de prueba y verificar firmas y sumas SHA-256. Un certificado de prueba incluido no demuestra por sí solo la autenticidad.

Arranca la VM con la ISO como unidad óptica y elige la opción de probar o instalar TuxOS. Los cambios de la sesión live se pierden al apagar.

## Instalar TuxOS con el instalador gráfico

Cuando quieras instalar TuxOS, abre **Instalar TuxOS** desde el escritorio live. El instalador gráfico te acompañará paso a paso.

### 1. Elegir el idioma

Después de elegir tu idioma, la pantalla de bienvenida te presenta TuxOS y te guía por los siguientes pasos.

![Pantalla de bienvenida de TuxOS (compilación 32)](docs/screenshots/TuxOS-20261217213544-es.webp)

### 2. Configurar teclado y región

Elige la distribución del teclado que prefieras y prueba algunos caracteres especiales para comprobar que todo funciona como esperas. Después podrás seleccionar tu región y zona horaria.

### 3. Elegir el disco y crear una cuenta

Selecciona el SSD virtual vacío, crea tu cuenta, ponle un nombre al ordenador y elige una contraseña larga y única. Esa misma contraseña te permitirá desbloquear tu carpeta personal cifrada.

### 4. Confirmar la instalación

Tómate un momento para revisar el resumen, prestando especial atención al disco de destino. La instalación solo empezará cuando confirmes expresamente tu elección. Mantén el ordenador encendido durante el proceso y retira la ISO al reiniciar, una vez que haya terminado correctamente.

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
