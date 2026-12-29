# TuxOS installer hardware support

## Current platform target

The current TuxOS desktop image is Debian Sid for x86-64 and boots through UEFI using a signed Unified Kernel Image and systemd-boot. Legacy BIOS/CSM is not a supported boot path in this release line.

## Storage buses and device names

The installer inventory and eligibility checks cover these Linux block-device families:

| Bus / device class | Typical Linux device | Inventory support |
| --- | --- | --- |
| SATA / ATA / SAS | `/dev/sda` | Yes |
| VirtIO block | `/dev/vda` | Yes |
| NVMe / PCIe | `/dev/nvme0n1` | Yes |
| eMMC | `/dev/mmcblk0` | Yes |
| USB mass storage (fixed or removable) | `/dev/sdX` | Yes |

External USB storage and removable eMMC/SD devices can be installation targets when they meet the capacity and safety checks. The live medium and its parent devices are independently excluded; mounted, read-only or otherwise busy devices are never offered. USB and removable-media targets are visibly identified in the drive inventory.

## Automated virtual-device qualification

The OVMF guest installation workflow runs the real installer against an isolated disposable target disk using four QEMU device models:

1. VirtIO block.
2. ICH9 AHCI/SATA, matching the common SATA controller model used by VirtualBox guests.
3. NVMe.
4. USB mass storage on xHCI, with a second writable VirtIO disk carrying a conflicting TUXOS_ROOT label.

### External USB installation

Use a dedicated blank SSD. Installation erases the entire selected disk. Start the live installer from a separate medium. Verify the USB designation, device path, model and capacity before confirming. After installation remove only the live medium. Leave the target connected, then select it in the UEFI boot menu. Shut down before disconnecting it. Secure Boot trust is specific to each computer, see [security](security.md).

The installer places the fallback loader on the target ESP. The installed initramfs uses the boot loader’s ESP identifier to locate the root and signed system slot on that disk. New installations use partition UUIDs for root, home and EFI. A missing or ambiguous slot must stop boot. Existing installations retain their original fstab until migrated. Do not attach bitwise clones with duplicate GPT identifiers.

Run `TUXOS_QEMU_DISK=usb TUXOS_EVIDENCE=evidence/usb python3 tests/boot.py` after the QA build with fdisk and e2fsprogs installed. The second VM starts from a different USB port with a new firmware snapshot and no ISO. The test checks BootOrder separately on each machine and checks the internal disk write counters after installation, staging, activation and rollback. The update comes from a temporary signed test feed.

Physical qualification remains open. Use two test PCs, a backed-up internal test disk and a dedicated external SSD. Compare the internal disk checksum offline and firmware boot order before and after the test on each PC. Verify cold boot, login, update, reboot and rollback with a persistent test file. Repeat with both UAS and USB mass-storage bridges. Do not use a production computer for destructive testing.

The VM receives no host block-device passthrough. The update-media device is located by its unique serial rather than by a fixed `/dev/vdX` name, so the target controller does not affect later update/rollback tests.

This provides controller-level coverage relevant to QEMU and VirtualBox, but is not a substitute for booting the ISO in the actual VirtualBox application.

## Destructive-write safety

The installer presents one explicit, localized confirmation naming the selected disk. It re-resolves the selected disk identity before repartitioning, after the repartition dry run, before each filesystem format, and before each system-image write. It also rejects duplicate or incomplete partition-label maps.

The experimental writer accepts eligible physical and virtual disks. QEMU identification is used only for QA instrumentation. Trusted privileged authorization and exclusive-device handling remain unresolved release blockers; use dedicated backed-up test media only.

## Qualification still required

- Run the ISO in VirtualBox itself with SATA and NVMe virtual controllers.
- Boot and enumerate real SATA, NVMe and eMMC hardware.
- Validate firmware, graphics, network and storage controller coverage on representative physical machines.
- Complete the trusted privileged authorization and device-exclusivity path before enabling physical writes.
- Only then publish an alpha that advertises installation to physical disks.

## Desktop firmware and printing

TuxOS uses Debian Sid packages from `main` and `non-free-firmware` without
external driver repositories. It already includes both Intel and AMD CPU
microcode and the main Intel, AMD and Nouveau graphics, audio and wireless
firmware families. The additional PC/laptop firmware covers older Intel and
Atheros wireless USB, Marvell, TI and ZD1211 wireless, additional Intel
devices, Cirrus audio, Broadcom, Cavium, QLogic, NetXen, Myricom and Netronome
network/storage adapters, ASpeed graphics and USB/video peripherals.

Debian's `printer-driver-all-enforce` installs its complete recommended
hardware printer-driver set even when the image disables Recommends.
The image also includes IPP-over-USB, Canon BJNP, HPLIP's native HP
backend and IJS PPDs, Foomatic model data and Gutenprint localizations.
CUPS continues to prefer driverless IPP where compatible. No external HP
plugin, proprietary NVIDIA driver or third-party printer download is
bundled. Some device models may still require unavailable firmware or a
manufacturer-specific plugin; support is not guaranteed for every model.

Firmware packages for ARM/mobile-only Qualcomm/Samsung hardware, robotics
boards, Marvell Prestera switch ASICs and version-specific proprietary NVIDIA
GSP drivers are intentionally not included in this x86 desktop image.
The Debian package copyright and redistribution notices remain intact.

Two older packages are deliberately excluded from the public images:
`firmware-ipw2x00` (Intel PRO/Wireless 2100, 2200 and 2915, ipw2100/ipw2200)
and `firmware-ivtv` (Hauppauge/Conexant iTVC15-family MPEG TV capture cards,
ivtv/pvrusb2). The Debian packages require affirmative individual acceptance
of the Intel single-user agreement or Hauppauge end-user agreement before
installation, with default refusal. Their transfers require the recipient to
agree to the terms; the Hauppauge license also specifies separate terms for
certain vendors. TuxOS does not accept these agreements for users, preseed
acceptance or bypass the Debian maintainer scripts. The normal upstream Intel
iwlwifi firmware and other supported firmware remain included. The package
audit also rejects either excluded package if a future dependency pulls it in.

### Size and qualification

On 2026-12-29, the authenticated Debian Sid indices resolved the new
firmware/printing set with no removals. Relative to the signed
20261228152538 ISO package manifest, the original dependency-closure estimate
(including the two now-excluded EULA packages) was 48,171,160 download bytes
and 325,551 KiB installed; these are conservative upper bounds for the
remaining set. Per-1MiB XZ/BCJ recompression
of the actual authenticated archive files estimates about 61 MB more
compressed root data; compressing all new firmware with zstd gives a
conservative ~39 MB additional initrd estimate. The projected ISO is
~1.871 GB (current 1,769,046,016 bytes), not a substitute for the measured
new image. The existing strict decimal 2 GB gate stays mandatory.

The build checks package presence, installed firmware payloads and actual
printer driver/filter executables. Native VM qualification queries CUPS
model discovery, verifies administrator vs normal-user authorization and
prints an actual PDF through a disposable IPP Everywhere device. This is
not a claim of physical compatibility or validation of every printer.
