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
| USB removable media | `/dev/sdX` | Deliberately excluded as a target for now |

External USB storage and removable eMMC/SD devices can be installation targets when they meet the capacity and safety checks. The live medium and its parent devices are independently excluded; mounted, read-only or otherwise busy devices are never offered. USB and removable-media targets are visibly identified in the drive inventory.

## Automated virtual-device qualification

The OVMF guest installation workflow runs the real installer against an isolated disposable target disk using three QEMU device models:

1. VirtIO block.
2. ICH9 AHCI/SATA, matching the common SATA controller model used by VirtualBox guests.
3. NVMe.

The VM receives no host block-device passthrough. The update-media device is located by its unique serial rather than by a fixed `/dev/vdX` name, so the target controller does not affect later update/rollback tests.

This provides controller-level coverage relevant to QEMU and VirtualBox, but is not a substitute for booting the ISO in the actual VirtualBox application.

## Destructive-write safety

The installer presents one explicit, localized confirmation naming the selected disk. It re-resolves the selected disk identity before repartitioning, after the repartition dry run, before each filesystem format, and before each system-image write. It also rejects duplicate or incomplete partition-label maps.

The privileged writer remains restricted to the isolated QEMU CI target until the trusted authorization and exclusive-device handling design is complete. This is intentional: the current Polkit policy allows an active live-session user to invoke the helper, so the UI confirmation alone is not a security boundary against another process in that session.

## Qualification still required

- Run the ISO in VirtualBox itself with SATA and NVMe virtual controllers.
- Boot and enumerate real SATA, NVMe and eMMC hardware.
- Validate firmware, graphics, network and storage controller coverage on representative physical machines.
- Complete the trusted privileged authorization and device-exclusivity path before enabling physical writes.
- Only then publish an alpha that advertises installation to physical disks.
