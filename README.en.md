# TuxOS

**Your computer. With Linux.**

[Deutsch](README.md) · English · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

With TuxOS, we would like to bring the freedom of Linux to your computer. We combine **KDE Plasma** with an immutable Debian Sid base, giving you a desktop that runs on Wayland and that you can make your own. Discover lets you install additional Flatpak apps in your own account, while LUKS2 protects your home directory with encryption.

You may already know Tuxphone, our Linux system for smartphones. TuxOS is its desktop counterpart, sharing both its technical foundations and the Tuxupdate application. You can enjoy TuxOS on its own, without needing a smartphone, an online account or a cloud service.

## Download TuxOS

| Platform | Status |
| --- | --- |
| Intel and AMD PCs (64-bit, UEFI) | In development |

Once the first ISO has been approved, you will find it together with its checksums on the [release page](https://github.com/LiohMoeller/TuxOS/releases).

> [!WARNING]
> TuxOS is in early development. There is no approved ISO yet. The installer currently accepts only the dedicated virtual test disk. **Installation erases the entire target drive.** Do not use a work computer yet.

## Install TuxOS with the graphical installer

When you are ready to install TuxOS, open **Install TuxOS** on the live desktop. The graphical installer will guide you through each step.

The following original screenshots come from the successful [build 104](https://github.com/LiohMoeller/TuxOS/actions/runs/50674920732). The drive and account details are examples from an English-language test system.

### 1. Choose your language

Choose your preferred language. On the welcome page the installer introduces TuxOS and guides you through the remaining steps.

![Choose your language (Build 104)](docs/screenshots/installer-104/installer-en.png)

### 2. Configure your keyboard

Choose the layout of your physical keyboard and test letters, numbers and special characters in the input field.

![Configure your keyboard (Build 104)](docs/screenshots/installer-104/keyboard.png)

### 3. Set your region and time

Choose your region and time zone so that dates, numbers and times are displayed correctly.

![Set your region and time (Build 104)](docs/screenshots/installer-104/region.png)

### 4. Select the target drive

For the current test version, select the empty virtual SSD. Check the drive name and size carefully. **Installation erases all data on the selected drive.**

![Select the target drive (Build 104)](docs/screenshots/installer-104/drive.png)

### 5. Create your account

Enter your name, username and a name for the computer. Choose a long, unique password, which you will use to sign in and unlock your LUKS2-encrypted home directory.

![Create your account (Build 104)](docs/screenshots/installer-104/account.png)

### 6. Review your settings

Take a moment to review the summary, paying particular attention to the target drive. Explicitly confirm that the entire drive may be erased before starting the installation.

![Review your settings (Build 104)](docs/screenshots/installer-104/review.png)

### 7. Install TuxOS

The installer checks signatures and sets up your system. Keep the computer switched on and do not remove the installation medium yet.

![Install TuxOS (Build 104)](docs/screenshots/installer-104/installation.png)

### 8. Restart

Once installation has completed successfully, restart the computer and remove the installation medium. You can then sign in with your new account.

![Restart (Build 104)](docs/screenshots/installer-104/complete.png)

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

## For developers and testers: try TuxOS in QEMU

[Builds and test results](https://github.com/LiohMoeller/TuxOS/actions) · [QEMU screenshots from build 32](https://github.com/LiohMoeller/TuxOS/actions/runs/50163060542)

**Test ISO for QEMU (AMD64):** [Current CI builds](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml). Choose a successful run no more than two days old and download `unqualified-ci-media` under Artifacts (GitHub sign-in required). The archive contains the ISO and verification files. Artifacts expire after two days. For isolated QEMU test VMs only; not an approved ISO.


Our reference VM uses UEFI, two CPU cores, 6 GiB of RAM and an empty 64 GiB virtual SSD. The actual minimum disk size depends on the image. Follow the [build guide](docs/build.md) to create a test image and verify its signatures and SHA-256 checksums. A bundled test certificate alone cannot establish authenticity.

Boot the VM with the ISO attached as an optical drive. Choose **Try or install TuxOS**. Changes to the live system disappear when you shut it down.

