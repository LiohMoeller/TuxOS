# TuxOS

**Your computer. With Linux.**

[Deutsch](README.md) · English · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

With TuxOS, we would like to bring the freedom of Linux to your computer. We combine **KDE Plasma** with an immutable Debian Sid base, giving you a desktop that runs on Wayland and that you can make your own. Discover lets you install additional Flatpak apps in your own account, while LUKS2 protects your home directory with encryption.

You may already know [Tuxphone](https://tuxphone.spacefun.ch/), our Linux system for smartphones. TuxOS is its desktop counterpart, sharing both its technical foundations and the Tuxupdate application. You can enjoy TuxOS on its own, without needing a smartphone, an online account or a cloud service.

## Download TuxOS

| Platform | Status |
| --- | --- |
| Intel and AMD PCs (64-bit, UEFI) | Release |

If you are upgrading from a UKI-based release, reinstall TuxOS after backing up your files. With firmware that trusts Debian’s shim, you can use Secure Boot without registering a TuxOS key. The kernel signature does not cover the separate initramfs or boot parameters.

**UEFI required:** TuxOS boots in UEFI mode only. Legacy BIOS boot is not supported. Enable UEFI in virtual machines as well, for example via OVMF in QEMU/KVM.

**[Download ISO · Checksums](https://github.com/LiohMoeller/TuxOS/releases/latest)** · [All versions](https://github.com/LiohMoeller/TuxOS/releases)

> [!WARNING]
> Installation erases the entire selected drive. If you install in a virtual machine, use an empty virtual disk.

## Install TuxOS with the graphical installer

When you are ready to install TuxOS, open **Install TuxOS** on the live desktop. The graphical installer will guide you through each step.

### 1. Choose your language

Choose your preferred language. On the welcome page the installer introduces TuxOS and guides you through the remaining steps.

![Choose your language](docs/screenshots/installer-current/installer-en.png)

### 2. Configure your keyboard

Choose the layout of your physical keyboard and test letters, numbers and special characters in the input field.

![Configure your keyboard](docs/screenshots/installer-current/keyboard.png)

### 3. Set your region and time

Choose your region and time zone so that dates, numbers and times are displayed correctly.

![Set your region and time](docs/screenshots/installer-current/region.png)

### 4. Select the target drive

Select the drive where you want to install TuxOS. Check its name and size to make sure you’ve selected the right drive. **Installation erases all data on the selected drive.**

![Select the target drive](docs/screenshots/installer-current/drive.png)

### 5. Create your account

Enter your name, username and a name for the computer. Choose a long, unique password, which you will use to sign in and unlock your LUKS2-encrypted home directory.

![Create your account](docs/screenshots/installer-current/account.png)

### 6. Review your settings

Take a moment to review the summary, paying particular attention to the target drive. Explicitly confirm that the entire drive may be erased before starting the installation.

![Review your settings](docs/screenshots/installer-current/review.png)

### 7. Install TuxOS

The installer checks signatures and sets up your system. Keep the computer switched on and do not remove the installation medium yet.

![Install TuxOS](docs/screenshots/installer-current/installation.png)

### 8. Restart

Once installation has completed successfully, restart the computer and remove the installation medium. You can then sign in with your new account.

![Restart](docs/screenshots/installer-current/complete.png)

## First start

After restarting, sign in with your new account using Plasma Login Manager, and your KDE Plasma desktop will welcome you.

![Plasma Login Manager](docs/screenshots/desktop-current/greeter-1.png)

Please keep your password somewhere safe, as you could lose access to your files without it. We recommend keeping separate, encrypted backups of important files.

## Install apps

TuxOS comes with a selection of useful applications, including Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview and Okular. If you need more, **Discover** lets you install and update Flatpak apps from Flathub, which is configured for your account. Should the list be empty, check your Internet connection and reopen Discover. You can also use `flatpak remotes --user` to see which sources are configured for your account.

![Discover on the installed Plasma desktop](docs/screenshots/desktop-current/plasma-discover.png)

## How do I get updates?

There are two ways to keep your computer up to date: **Tuxupdate** takes care of system updates, while Discover handles app updates. Unlike a traditional Debian installation, TuxOS updates its immutable base as a whole rather than upgrading individual system packages with apt. Two system slots let you return to the previous available version if needed without rolling back your personal files or settings.

![Tuxupdate – system update](docs/screenshots/desktop-current/tuxupdate.png)

The [build workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) runs on relevant changes, manually and every Monday.

[SSH for troubleshooting](docs/ssh.md): disabled by default; start manually after local login.

## Help and licences

We would love to hear about your experience with TuxOS. If something does not work as expected, please [report an issue](https://github.com/LiohMoeller/TuxOS/issues) with the image version and error message so that we can help. Remember to remove any personal data before sharing logs.

[Architecture](docs/architecture.md) · [Security](docs/security.md) · [Test evidence](docs/validation.md)

Original code is licensed under [GPL-3.0-or-later](LICENSE). See [artwork credits](branding/CREDITS) for image and icon licences.

Related projects: [Tuxphone](https://tuxphone.spacefun.ch/) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)

## For developers and testers: try TuxOS in QEMU

[Builds and test results](https://github.com/LiohMoeller/TuxOS/actions)

[All versions · ISO · Checksums](https://github.com/LiohMoeller/TuxOS/releases)

Our reference VM uses UEFI, two CPU cores, 6 GiB of RAM and an empty 64 GiB virtual SSD. The actual minimum disk size depends on the image. Follow the [build guide](docs/build.md) to create a test image and verify its signatures and SHA-256 checksums. A bundled test certificate alone cannot establish authenticity.

Boot the VM with the ISO attached as an optical drive. Choose **TuxOS Live**. Changes to the live system disappear when you shut it down.
