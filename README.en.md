# TuxOS

**Your computer. With Linux.**

[Deutsch](README.md) · English · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

TuxOS combines **KDE Plasma** with an immutable Debian Sid base. The desktop runs on Wayland and can be customised as usual. Install additional apps as Flatpaks in your own account using Discover. Your home directory is encrypted with LUKS2.

TuxOS is the desktop counterpart to Tuxphone. Both projects share technical foundations and Tuxupdate. You do not need a smartphone, online account or cloud service.

## Computers and images

| Platform | Status |
| --- | --- |
| Intel and AMD PCs (64-bit, UEFI) | In development |
| QEMU (AMD64, UEFI) | VM-tested |

> [!WARNING]
> TuxOS is in early development. There is no approved ISO yet. The installer currently accepts only the dedicated virtual test disk. **Installation erases the entire target drive.** Do not use a work computer yet.

[Builds and test results](https://github.com/LiohMoeller/TuxOS/actions) · [QEMU screenshots from build 32](https://github.com/LiohMoeller/TuxOS/actions/runs/50163060542)

**Test ISO for QEMU (AMD64):** [Current CI builds](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) · [Tested build 35](https://github.com/LiohMoeller/TuxOS/actions/runs/50261124669). Choose a successful run no more than two days old and download `unqualified-ci-media` under Artifacts (GitHub sign-in required). The archive contains the ISO and verification files. Artifacts expire after two days. For isolated QEMU test VMs only; not an approved ISO.

## Try TuxOS in QEMU

Our reference VM uses UEFI, two CPU cores, 6 GiB of RAM and an empty 64 GiB virtual SSD. The actual minimum disk size depends on the image. Follow the [build guide](docs/build.md) to create a test image and verify its signatures and SHA-256 checksums. A bundled test certificate alone cannot establish authenticity.

Boot the VM with the ISO attached as an optical drive. Choose **Try or install TuxOS**. Changes to the live system disappear when you shut it down.

## Install TuxOS with the graphical installer

Open **Install TuxOS** on the live desktop.

### 1. Choose a language

The welcome page introduces TuxOS and guides you through the installation.

![TuxOS installer welcome page (build 32)](docs/screenshots/TuxOS-20261217213544-en.webp)

### 2. Configure keyboard and region

Select your keyboard layout and test special characters. Then choose your region and time zone.

### 3. Choose a drive and create an account

Select the empty virtual SSD. Create your account, name your computer and choose a long, unique password. This password also unlocks your encrypted home directory.

### 4. Confirm installation

Review your settings and the target drive. Installation starts only after your explicit confirmation. Keep the computer switched on. After successful installation, remove the ISO when restarting.

## First start

Sign in with your new account using Plasma Login Manager. KDE Plasma opens after login.

![Plasma Login Manager (build 32)](docs/screenshots/TuxOS-20261217213544-greeter.webp)

Keep your password safe. Without it or a recovery method set up beforehand, you may lose access to your files. Keep separate encrypted backups.

## Install apps

TuxOS includes Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview and Okular. Use **Discover** to install and update Flatpak apps from Flathub. Flathub is configured for your account. If the list is empty, check your Internet connection and open Discover again. Run `flatpak remotes --user` to inspect your personal sources.

![Discover on the installed Plasma desktop (build 27)](docs/screenshots/TuxOS-20261217202918-desktop.webp)

## How do I get updates?

Use **Tuxupdate** for system updates and Discover for app updates. The immutable base is updated as a whole, not with individual apt upgrades. Two system slots let you return to the previous available version; they do not roll back personal files or settings.

![Tuxupdate alpha8 – system update (build 32)](docs/screenshots/TuxOS-20261217213544-tuxupdate.webp)

The [build workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) runs on relevant changes, manually and every Monday. The public update channel is not yet approved.

## Help and licences

[Report an issue](https://github.com/LiohMoeller/TuxOS/issues) with your image version and error message. Remove personal data from logs.

[Architecture](docs/architecture.md) · [Security](docs/security.md) · [Test evidence](docs/validation.md)

Original code is licensed under [GPL-3.0-or-later](LICENSE). See [artwork credits](branding/CREDITS) for image and icon licences.

Related projects: [Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)
