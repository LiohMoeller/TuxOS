# TuxOS

**Your computer. With Linux.**

[Deutsch](README.md) · English · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

With TuxOS, we would like to bring the freedom of Linux to your computer. We combine **KDE Plasma** with an immutable Debian Sid base, giving you a desktop that runs on Wayland and that you can make your own. Discover lets you install additional Flatpak apps in your own account, while LUKS2 protects your home directory with encryption.

You may already know Tuxphone, our Linux system for smartphones. TuxOS is its desktop counterpart, sharing both its technical foundations and the Tuxupdate application. You can enjoy TuxOS on its own, without needing a smartphone, an online account or a cloud service.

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

When you are ready to install TuxOS, open **Install TuxOS** on the live desktop. The graphical installer will guide you through each step.

### 1. Choose a language

Once you have chosen your language, the welcome page introduces TuxOS and guides you through the remaining steps.

![TuxOS installer welcome page (build 32)](docs/screenshots/TuxOS-20261217213544-en.webp)

### 2. Configure keyboard and region

Choose your preferred keyboard layout and try typing a few special characters to make sure everything works as expected. You can then select your region and time zone.

### 3. Choose a drive and create an account

Select the empty virtual SSD for installation, then create your account, give your computer a name and choose a long, unique password. This is also the password you will use to unlock your encrypted home directory.

### 4. Confirm installation

Take a moment to review your settings, paying particular attention to the target drive. The installer will only begin once you explicitly confirm your choices. Please keep the computer switched on throughout the installation and remove the ISO when restarting after it completes successfully.

## First start

After restarting, sign in with your new account using Plasma Login Manager, and your KDE Plasma desktop will welcome you.

![Plasma Login Manager (build 32)](docs/screenshots/TuxOS-20261217213544-greeter.webp)

Please keep your password somewhere safe, as you could lose access to your files without it or a recovery method set up beforehand. We recommend keeping separate, encrypted backups of important files.

## Install apps

TuxOS comes with a selection of useful applications, including Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview and Okular. If you need more, **Discover** lets you install and update Flatpak apps from Flathub, which is configured for your account. Should the list be empty, check your Internet connection and reopen Discover. You can also use `flatpak remotes --user` to see which sources are configured for your account.

![Discover on the installed Plasma desktop (build 27)](docs/screenshots/TuxOS-20261217202918-desktop.webp)

## How do I get updates?

There are two ways to keep your computer up to date: **Tuxupdate** takes care of system updates, while Discover handles app updates. Unlike a traditional Debian installation, TuxOS updates its immutable base as a whole rather than upgrading individual system packages with apt. Two system slots let you return to the previous available version if needed without rolling back your personal files or settings.

![Tuxupdate alpha8 – system update (build 32)](docs/screenshots/TuxOS-20261217213544-tuxupdate.webp)

The [build workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) runs on relevant changes, manually and every Monday. The public update channel is not yet approved.

## Help and licences

We would love to hear about your experience with TuxOS. If something does not work as expected, please [report an issue](https://github.com/LiohMoeller/TuxOS/issues) with the image version and error message so that we can help. Remember to remove any personal data before sharing logs.

[Architecture](docs/architecture.md) · [Security](docs/security.md) · [Test evidence](docs/validation.md)

Original code is licensed under [GPL-3.0-or-later](LICENSE). See [artwork credits](branding/CREDITS) for image and icon licences.

Related projects: [Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)
