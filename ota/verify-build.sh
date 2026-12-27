# Shared verification for the initial release and later promotions. Source from a clean publishing job.
set +x
set -euo pipefail
umask 077
readonly repo=LiohMoeller/TuxOS
readonly tag=ota-amd64-bls-v1
die() { echo "TuxOS release: $*" >&2; exit 1; }
[[ $# == 2 ]] || die 'expected media and OTA artifact directories'
[[ ${GITHUB_REPOSITORY:-} == "$repo" && ${GITHUB_REF:-} == refs/heads/main && ${GITHUB_SHA:-} =~ ^[0-9a-f]{40}$ ]] ||
    die 'release requires the official main workflow'
media=$(realpath "$1")
artifact=$(realpath "$2")
ota="$artifact/ota"
keyring="$artifact/update-key.gpg"
[[ -d "$ota" && -f "$keyring" ]] || die 'OTA artifact layout is incomplete'
pins=ota/signing.fingerprints
# Pin values are data, never sourced as shell commands.
gpg_pin=$(sed -n 's/^GPG_FINGERPRINT=//p' "$pins")
cert_pin=$(sed -n 's/^IMAGE_CERT_SHA256=//p' "$pins")
[[ "$gpg_pin" =~ ^[0-9A-F]{40}$ && "$cert_pin" =~ ^[0-9a-f]{64}$ ]] || die 'invalid signing pins'
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export GNUPGHOME="$tmp/gpg"
mkdir -m700 "$GNUPGHOME"
export GH_HOST=github.com
unset GH_REPO
# Check the ISO, full media manifest, package audit, certificate and commit.
iso=$(tools/verify-media "$media" "$cert_pin" | tail -n 1)
[[ "$iso" =~ ^TuxOS-([0-9]{8})-?([0-9]{6})\.iso$ ]] || die 'invalid verified media filename'
version=${BASH_REMATCH[1]}${BASH_REMATCH[2]}
test "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["commit"])' "$media/build.json")" = "$GITHUB_SHA"
test "$(cat "$media/update.fingerprint")" = "$gpg_pin"
actual=$(gpg --batch --no-options --show-keys --with-colons "$keyring")
test "$(awk -F: '$1=="pub"{n++}END{print n+0}' <<<"$actual")" = 1
test "$(awk -F: '$1=="fpr"{print $10;exit}' <<<"$actual")" = "$gpg_pin"
# Strictly validate the five expected OTA resources and all bytes.
gpgv --keyring "$keyring" "$ota/SHA256SUMS.gpg" "$ota/SHA256SUMS"
python3 - "$ota" "$version" <<'PY'
import re,sys
from pathlib import Path
root=Path(sys.argv[1]); version=sys.argv[2]
expected={f"tuxos_{version}.{suffix}" for suffix in ("usr.raw","verity.raw","linux","initrd","conf")}
lines=(root/"SHA256SUMS").read_text().splitlines()
names=set()
for line in lines:
    m=re.fullmatch(r"[0-9a-f]{64}  ([A-Za-z0-9._]+)",line)
    if not m or m[1] not in expected or m[1] in names:
        raise SystemExit("Unexpected or duplicate OTA manifest entry")
    p=root/m[1]
    if not p.is_file() or p.is_symlink():
        raise SystemExit("Missing or invalid OTA file")
    names.add(m[1])
if names!=expected:
    raise SystemExit("Incomplete OTA manifest")
PY
(cd "$ota" && sha256sum --strict -c SHA256SUMS)
entry="$ota/tuxos_$version.conf"
sbverify --list "$ota/tuxos_$version.linux" >"$tmp/signatures" 2>&1
grep -q 'signature 1' "$tmp/signatures"
hash=$(sed -n 's/.* tuxos.hash=\([a-f0-9]*\) .*/\1/p' "$entry")
[[ "$hash" =~ ^[0-9a-f]{64}$ ]] || die 'Invalid verity hash'
cmp "$entry" - <<EOF
title TuxOS
sort-key tuxos
version $version
linux /EFI/TuxOS/tuxos_$version.linux
initrd /EFI/TuxOS/tuxos_$version.initrd
options root=/dev/tuxos-root rw rootwait tuxos.slot=$version tuxos.hash=$hash splash
EOF
veritysetup verify "$ota/tuxos_$version.usr.raw" "$ota/tuxos_$version.verity.raw" "$hash"

target=$(gh api --hostname github.com "repos/$repo" --jq '.full_name + " " + (.id|tostring)')
[[ "$target" == "$repo 1499240780" ]] || die 'wrong repository'
