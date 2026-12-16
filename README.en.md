# TuxOS

**Your computer. With Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português](README.pt-BR.md) · [日本語](README.ja.md)

TuxOS is a modern Linux operating system for AMD64 PCs and laptops. It combines the up-to-date software of Debian Sid with KDE Plasma 6 and Wayland. The read-only base system is integrity-checked with dm-verity. Install apps through Discover as Flatpaks; Tuxupdate manages system updates. TuxOS is the desktop counterpart to Tuxphone, sharing technical foundations. No phone, online account or cloud service is required.

> **Development status:** Technical alpha: live boot, installation, reboot, login, Discover, update and rollback have passed tests in QEMU. No ISO has been approved yet. The installer accepts only the dedicated QEMU test disk; the production update channel and physical hardware are not qualified. Do not use these images on a work computer. [Test results](https://github.com/LiohMoeller/TuxOS/actions/runs/49836977307) · [Source code](https://github.com/LiohMoeller/TuxOS)

[Project website](https://liohmoeller.github.io/TuxOS/en/) · [Test results / QEMU](docs/validation.md)

## Real QEMU screenshots

![Earlier installer · Welcome](docs/screenshots/TuxOS-20261216134600-en.png)

*These screenshots document an earlier development stage, not the redesigned installer.*

[Earlier installer · Installation complete](docs/screenshots/TuxOS-20261216140152-installed.png) · [Plasma login after booting from the virtual SSD](docs/screenshots/TuxOS-20261216144024-greeter.png)

## Installation

The reference VM uses UEFI, two cores, 6 GiB of memory and an empty 64 GiB disk. The minimum disk size varies with the image. Follow the [build guide](docs/build.md) to verify the certificate fingerprint against an independent source, the signature of SHA256SUMS and every file digest. A bundled test certificate cannot establish authenticity on its own.

Boot the ISO as an optical disk in the test VM. For future approved hybrid images, use KDE ISO Image Writer to write the complete image to a spare USB drive. Check the model and size first. All contents of the destination will be lost.

The temporary live session discards changes on shutdown. Open **Install TuxOS**, choose your language, test the keyboard, and review the region and time zone. Select an empty disk, create an account and review the partition plan. Explicit confirmation erases the whole drive. Dual boot is unavailable. Remove the installation medium on restart after a successful installation.

## Applications and personal data

The base includes Dolphin, Konsole, Kate, Discover and Firefox from Sid for offline use. On first login Flathub is configured for the current user from local metadata. Downloading apps needs a connection. Verify the remote with `flatpak remotes --user`. Removing it intentionally should persist.

The first user receives sudo access. Each systemd-homed user has a LUKS2 home. Use `homectl passwd` to change the login password and `sudo homectl create NAME --storage=luks --fs-type=ext4` for another user after checking free space. Plasma account management still needs validation. Locking an active session can leave data unlocked. Log out completely and check `homectl inspect NAME`. Keep an encrypted backup. Losing the password without a recovery method may mean losing all data.

## Updates and recovery

Tuxupdate manages system images. Avoid apt upgrades. Two slots hold /usr and its verity trees. A signed kernel image selects a version at boot. The previous systemd-boot entry is the intended fallback after a successful update. It cannot restore personal files or persistent settings. The public channel and automatic recovery have not been qualified.

Intel, AMD, Mesa, open NVIDIA drivers, Wi-Fi, audio, printers and scanners need testing on physical devices. Proprietary NVIDIA modules are absent. Factory Secure Boot keys do not trust the CI certificate. See [security](docs/security.md) for system-wide network secrets and other unencrypted data, [architecture](docs/architecture.md) for shared components and [builds](docs/build.md) for Monday CI and local tests.

Original code uses [GPL-3.0-or-later](LICENSE). Third-party terms remain in force. See [credits](branding/CREDITS) for the NASA and VibeOS space composition and Larry Ewing’s Tux.

## Related projects

[Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate) · [Contribute](https://github.com/LiohMoeller/TuxOS/issues)
