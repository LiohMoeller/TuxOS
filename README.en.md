# TuxOS

**Your computer. With Linux.**

TuxOS brings Debian Sid, Plasma 6 and Wayland to AMD64 PCs. It shares Tuxupdate and several design choices with Tuxphone. The computer needs no phone, online account or cloud service to install the system.

![TuxOS installer on the live desktop](docs/screenshots/TuxOS-20261217202918-en.webp)

![New Plasma Login Manager](docs/screenshots/TuxOS-20261217202918-greeter.webp)

[Installed Plasma desktop with Discover](docs/screenshots/TuxOS-20261217202918-desktop.webp) · [Tuxupdate](docs/screenshots/TuxOS-20261217202918-tuxupdate.webp) · [Original QEMU screenshots from build 27 (20261217202918)](https://github.com/LiohMoeller/TuxOS/actions/runs/50150181095)

> Development only. There is no approved ISO. [Actions](https://github.com/LiohMoeller/TuxOS/actions) holds short-lived test results. The installer currently accepts only the dedicated test SSD inside QEMU.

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
