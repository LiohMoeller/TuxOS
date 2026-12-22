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

## Follow-up: live and installed evidence

[Run 51105011206, vm-evidence](https://github.com/LiohMoeller/TuxOS/actions/runs/51105011206/artifacts/17569288562), same day. The independent Qt/KMS confirmation was rendered and the QEMU mouse-click test completed installation without touching the guard disk.

| Boot | Kernel + userspace | graphical.target (userspace) |
|---|---:|---:|
| Optical live | 12.884 s | 8.961 s |
| USB live | 14.780 s | 9.046 s |
| Secure optical live | 12.487 s | 8.942 s |
| Secure USB live | 14.788 s | 8.975 s |
| USB installer VM live (optical medium) | 12.461 s | 8.878 s |
| First installed boot (USB target, no Secure Boot) | 27.679 s | 21.879 s |

All five live boots report `QA_LIVE_LDCONFIG_CACHE_READY`; both Secure Boot live boots report `QA_SECURE_BOOT_ACTIVE`. The live measurements improved by roughly 16 seconds. The installed critical chain still contains `ldconfig.service` (12.676 s). Since installed /etc is mutable and carried across OTA and rollback, the presence of a build-time cache alone is not enough to prove that this scan is redundant. The next QA run records whether the installed cache and stock loader configuration match the image before and after ldconfig, and lists configuration filenames, without changing installed boot behavior. This also distinguishes the first boot from update/rollback. No security or necessary service is disabled. The installed-system delay is still under investigation.

## Installed first-boot evidence

[Run 51118384999, vm-evidence](https://github.com/LiohMoeller/TuxOS/actions/runs/51118384999/artifacts/17574764373) recorded the installed USB target's first boot at 32.483 s, with 15.247 s in the critical-chain loader scan. The cache and both stock configuration snippets matched the image byte-for-byte before and after the scan. Subsequent boots (including OTA and rollback) took 15.632, 15.405 and 15.273 s without that critical-chain scan.

Only the fresh installer now writes a one-use marker containing the verified image's root hash. The existing distribution unit retains its original update conditions and scan. It skips the scan only if the marker is consumed, the active image hash matches, the mounted /usr and base are read-only and backed by the verity device with no submounts, and the cache, configuration and library aliases match the base. Any mismatch, helper failure or absent marker falls back to the upstream scan. No global masking or modification of systemd's update timestamps is involved. The next VM run must demonstrate the new first-boot timing and prove that subsequent OTA and rollback boots do not reuse this marker. No improved installed timing is yet claimed.

The same run completed the actual USB graphical confirmation and signed OTA/rollback path, but stopped at the VirtIO confirmation: the dialog displayed the genuine device path, size and vendor ID `0x1af4` rather than the expected VirtIO label. The renderer now displays VirtIO alongside that metadata (rather than replacing it); the on-screen OCR and actual pointer-click requirements are unchanged.

[Run 51131510230](https://github.com/LiohMoeller/TuxOS/actions/runs/51131510230/artifacts/17582236575) confirms the first-install cache reuse marker and its consumption, but the USB login test sent the password while the greeter screenshot was still entirely black. The rejected-password probe had behaved as expected; no successful login occurred. The host test now waits for two rendered frames showing the installed account and greeter controls before sending the real password, rather than assuming that the running KWin process plus a fixed sleep means the UI is ready. The actual PAM unlock and all update/rollback checks remain required. Installed graphical-session timing is still unverified.

[Run 51141745852, vm-evidence](https://github.com/LiohMoeller/TuxOS/actions/runs/51141745852/artifacts/17583204843) successfully installed on USB, rendered all four greeters, completed real PAM login, passwordless updatectl authorization, signed OTA, EFI migration and rollback. The first installed boot measured **13.788 s** (4.446 s kernel + 9.341 s userspace), with the loader-cache condition taking only 717 ms instead of the previous 15.247 s scan. Subsequent boots were 12.536, 12.392 and 12.460 s; the exact cache checks continued to pass and the one-use marker was not reused. These results are QEMU systemd-analyze measurements, not measured physical hardware boot-to-login time.

The next controller's actual VirtIO confirmation displayed the correct path, size, VirtIO and vendor ID, and data-loss warning. OCR misread the uppercase I and numeric vendor ID as `VirtlO Oxlaf4`. The test now handles those exact confusable characters and additionally requires the device path and GiB units. The explicit mouse click, trusted VT authorization and all downstream checks remain mandatory.

[Run 51149865955](https://github.com/LiohMoeller/TuxOS/actions/runs/51149865955/artifacts/17590162353) completed USB, VirtIO and SATA installation, login, signed OTA and rollback. The NVMe screenshot displayed the correct drive model and path, but Tesseract read the numeric zero in `/dev/nvme0n1` as O. Allow that exact OCR confusable and check that the rendered drive path appears both beside the exact capacity and within the destructive warning. No authorization or storage check is bypassed.
