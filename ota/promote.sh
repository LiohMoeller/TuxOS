#!/bin/bash
# Reuse the signed artifacts of the successful, explicitly marked main push.
set -euo pipefail
[[ ${GITHUB_EVENT_NAME:-} == push && ${GITHUB_JOB:-} == publish-ota ]] || exit 1
source ota/verify-build.sh
grep -Fxq "https://github.com/$repo/releases/download/$tag" <(
    sed -n "s,.*'\(https://github.com/[^']*releases/download/[^']*\)'.*,\1,p" config/desktop)
python3 -I ota/check-image.py "$media/$iso" "$ota/SHA256SUMS" "$version"
python3 -I ota/promote.py "$media" "$ota" "$keyring" "$version" "$tmp" "$iso"
