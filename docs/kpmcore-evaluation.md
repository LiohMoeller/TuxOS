# KPMcore evaluation for the TuxOS installer

## Result

Debian Sid provides KPMcore as `libkpmcore13` and `libkpmcore-dev`. The current Sid package metadata identifies the KF6/Qt 6 development stack and the library is the same KDE Partition Manager core used by Calamares. Upstream documents device discovery through `CoreBackendManager` / `DeviceScanner` and exposes device and partition objects.

## Prototype status

A standalone, read-only C++ inventory executable now exists at `installer/kpmcore-inventory.cpp`. It uses KPMcore's Linux backend to enumerate disks and partition metadata as JSON. CI compiles it against the Debian Sid KPMcore/Qt 6 development packages and runs a schema smoke test. It is a QA/prototype tool only; it is not installed into the live image or used as a privileged runtime dependency yet.

## TuxOS integration decision

The current installer is a Python/PyQt6 + Kirigami application. Debian's KPMcore package is a native C++ library; the supported upstream interface is C++, and there is no Python binding in the Sid package. Directly importing it from the existing Python process is therefore not an option.

A native Qt 6 bridge is technically feasible:
- initialize the KPMcore backend before scanning;
- use its device scanner and operation stack to obtain a device/partition model;
- expose a read-only, typed inventory to the existing Kirigami UI;
- do not use KPMcore partition operations for TuxOS installation writes.

However, this introduces a compiled C++ component, KF6 development/runtime dependencies and a second device-discovery implementation alongside the existing `lsblk` JSON path. It should only replace that path after a build-tested proof of concept demonstrates that KPMcore supplies information not reliably available from the current Linux block-device interfaces.

## Current implementation

The installer currently uses `lsblk --json` and sysfs for the live inventory and stable identity checks. The live desktop includes KDE Partition Manager as a standalone utility. The installer uses UDisks as the live user for explicit unmount requests and keeps the KPMcore comparison tool in CI only. `systemd-repart` remains the only partition-layout writer and owns the TuxOS-specific ESP, A/B verity system partitions, root and home layout. KPMcore must not become a competing partition writer.

## Follow-up acceptance criteria for a KPMcore bridge

1. Build against the exact Debian Sid KF6/Qt 6 packages used by the image.
2. Enumerate NVMe, SATA, VirtIO and VirtualBox SATA/NVMe devices in disposable VM tests.
3. Expose partition table, partition type, filesystem, size and device relationships without changing disk state.
4. Verify that scanning never invokes KPMcore write jobs or its privileged external-command helper.
5. Compare results with `lsblk`/sysfs and reject ambiguous or inconsistent device graphs.
6. Keep the existing backend identity, live-media exclusion, mount/busy checks and `systemd-repart` dry-run.

## References

- Debian Sid package: `libkpmcore-dev` / `libkpmcore13`.
- KPMcore upstream: https://github.com/KDE/kpmcore
- KPMcore documents `CoreBackendManager::load()` and `DeviceScanner` for device discovery.
