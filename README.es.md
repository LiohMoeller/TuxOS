# TuxOS

**Tu ordenador. Con Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · Español · [Nederlands](README.nl.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

TuxOS combina **KDE Plasma** con una base inmutable de Debian Sid. El escritorio funciona con Wayland y se puede personalizar como siempre. Instala aplicaciones adicionales como Flatpaks en tu cuenta con Discover. Tu carpeta personal está cifrada con LUKS2.

TuxOS es la variante de escritorio de Tuxphone. Ambos proyectos comparten bases técnicas y Tuxupdate. No necesitas un teléfono, cuenta en línea ni servicios en la nube.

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

Abre **Instalar TuxOS** en el escritorio live.

### 1. Elegir el idioma

La pantalla inicial presenta TuxOS y te guía durante la instalación.

![Pantalla de bienvenida de TuxOS (compilación 32)](docs/screenshots/TuxOS-20261217213544-es.webp)

### 2. Configurar teclado y región

Elige la distribución del teclado y prueba caracteres especiales. Después elige la región y la zona horaria.

### 3. Elegir el disco y crear una cuenta

Selecciona el SSD virtual vacío, crea tu cuenta, asigna un nombre al ordenador y elige una contraseña larga y única. También desbloquea tu carpeta personal cifrada.

### 4. Confirmar la instalación

Revisa el resumen y el disco de destino. La instalación solo comienza tras tu confirmación explícita. Mantén el ordenador encendido y retira la ISO al reiniciar tras finalizar correctamente.

## Primer inicio

Inicia sesión con tu nueva cuenta en Plasma Login Manager. Se abre KDE Plasma.

![Inicio de sesión de Plasma (compilación 32)](docs/screenshots/TuxOS-20261217213544-greeter.webp)

Guarda tu contraseña de forma segura. Sin ella ni un método de recuperación preparado, puedes perder el acceso a tus archivos. Conserva copias de seguridad cifradas por separado.

## Instalar aplicaciones

TuxOS incluye Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview y Okular. Usa **Discover** para instalar y actualizar Flatpaks de Flathub, configurado para tu cuenta. Si la lista está vacía, comprueba Internet y vuelve a abrir Discover. `flatpak remotes --user` muestra tus fuentes personales.

![Discover en el escritorio Plasma instalado (compilación 27)](docs/screenshots/TuxOS-20261217202918-desktop.webp)

## ¿Cómo recibo actualizaciones?

Usa **Tuxupdate** para el sistema y Discover para las aplicaciones. La base inmutable se actualiza como un todo, no mediante paquetes individuales de apt. Dos ranuras de sistema permiten volver a la versión anterior disponible; no restauran archivos ni ajustes personales.

![Tuxupdate alpha8 – actualización del sistema (compilación 32)](docs/screenshots/TuxOS-20261217213544-tuxupdate.webp)

El [workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) crea imágenes con cambios relevantes, manualmente y cada lunes. El canal público aún no está aprobado.

## Ayuda y licencias

[Informa de un problema](https://github.com/LiohMoeller/TuxOS/issues) con la versión de la imagen y el error. Elimina datos personales de los registros.

[Arquitectura](docs/architecture.md) · [Seguridad](docs/security.md) · [Pruebas](docs/validation.md)

Código original bajo [GPL-3.0-or-later](LICENSE). Consulta los [créditos](branding/CREDITS) de imágenes e iconos.

Proyectos relacionados: [Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)
