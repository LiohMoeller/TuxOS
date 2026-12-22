# Boot timing investigation

QEMU baseline, 22 December 2026: [PR 17 run 51092479941, vm-evidence](https://github.com/LiohMoeller/TuxOS/actions/runs/51092479941/artifacts/17564616195). These are VM measurements, not a physical-machine benchmark.

| Live medium | Kernel + userspace | graphical.target (userspace) | ldconfig.service |
|---|---:|---:|---:|
| Optical | 29.706 s | 25.671 s | 15.451 s |
| USB | 31.198 s | 25.003 s | 14.653 s |
| Optical with Secure Boot | 28.981 s | 25.059 s | 14.856 s |
| USB with Secure Boot | 31.196 s | 24.924 s | 14.754 s |
| USB installer VM | 29.030 s | 24.973 s | 14.735 s |

The critical chain consistently runs through `systemd-update-done.service`, waiting on `ldconfig.service`. NetworkManager takes less than a second; neither it nor security, homed, verity, audio or other required boot services should be disabled. The warnings in the boot journal do not identify another comparable blocking delay.

The live image already has a read-only library tree and a matching loader cache. Generate it explicitly after assembling the image, record the cache/configuration checksums, and let the live initramfs create an ephemeral marker only if the verity-checked cache and configuration match. The standard service remains intact; its added condition skips the redundant live-only scan. If validation fails, the upstream service runs normally. Installed boot, update and rollback must not inherit the marker and continue using the distribution's original update condition.

Follow-up evidence must show the actual QEMU live boot, the condition and cache check, plus installed boot timing and successful signed update/rollback. The baseline stopped at installer confirmation, so installed timing is not yet available and no installed boot-time optimization is claimed.
