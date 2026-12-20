#!/bin/bash
# Publish ONLY the first regular AMD64 alpha, from a successful signed main build.
# No private signing material or extra build is used here.
set +x
set -euo pipefail
umask 077
readonly repo=LiohMoeller/TuxOS
readonly tag=ota-amd64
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
[[ "$iso" =~ ^TuxOS-[0-9]{14}\.iso$ ]] || die 'invalid verified media filename'
version=${iso#TuxOS-}; version=${version%.iso}
test "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["commit"])' "$media/build.json")" = "$GITHUB_SHA"
test "$(cat "$media/update.fingerprint")" = "$gpg_pin"
actual=$(gpg --batch --no-options --show-keys --with-colons "$keyring")
test "$(awk -F: '$1=="pub"{n++}END{print n+0}' <<<"$actual")" = 1
test "$(awk -F: '$1=="fpr"{print $10;exit}' <<<"$actual")" = "$gpg_pin"
# Strictly validate the three expected OTA resources and all bytes.
gpgv --keyring "$keyring" "$ota/SHA256SUMS.gpg" "$ota/SHA256SUMS"
python3 - "$ota" "$version" <<'PY'
import re,sys
from pathlib import Path
root=Path(sys.argv[1]); version=sys.argv[2]
expected={f"tuxos_{version}.{suffix}" for suffix in ("usr.raw","verity.raw","efi")}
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
uki="$ota/tuxos_$version.efi"
sbverify --cert "$media/test.pem" "$uki"
objcopy --dump-section ".cmdline=$tmp/cmdline" "$uki" "$tmp/uki-copy"
hash=$(tr -d '\000' < "$tmp/cmdline" | tr ' ' '\n' | sed -n 's/^tuxos.hash=//p')
slot=$(tr -d '\000' < "$tmp/cmdline" | tr ' ' '\n' | sed -n 's/^tuxos.slot=//p')
[[ "$hash" =~ ^[0-9a-f]{64}$ && "$slot" == "$version" ]] || die 'UKI root hash or slot missing'
veritysetup verify "$ota/tuxos_$version.usr.raw" "$ota/tuxos_$version.verity.raw" "$hash"

# Use the normal OTA feed; never publish a QA-key build or replace an existing
# release. Future promotion must preserve previous versioned assets and protect
# existing clients. This first-release operation is intentionally no-clobber.
target=$(gh api --hostname github.com "repos/$repo" --jq '.full_name + " " + (.id|tostring)')
[[ "$target" == "$repo 1499240780" ]] || die 'wrong repository'
release_tags=$(gh api --hostname github.com --paginate "repos/$repo/releases" --jq '.[].tag_name')
git_tags=$(gh api --hostname github.com --paginate "repos/$repo/tags" --jq '.[].name')
if grep -Fxq "$tag" <<<"$release_tags" || grep -Fxq "$tag" <<<"$git_tags"; then
    die 'initial release or tag already exists; do not overwrite it'
fi

stage="$tmp/assets"
mkdir "$stage"
for name in "tuxos_$version.usr.raw" "tuxos_$version.verity.raw" "tuxos_$version.efi" SHA256SUMS SHA256SUMS.gpg; do
    ln "$ota/$name" "$stage/$name" || cp "$ota/$name" "$stage/$name"
done
cp "$keyring" "$stage/update-key.gpg"
for name in build.json changes.txt commit.txt packages.tsv package-origins.tsv test.pem update.fingerprint; do
    cp "$media/$name" "$stage/$name"
done
cp "$media/SHA256SUMS" "$stage/ISO-SHA256SUMS"
cp "$media/SHA256SUMS.sig" "$stage/ISO-SHA256SUMS.sig"
# GitHub's per-asset cap is strictly below 2 GiB. Preserve the exact signed
# ISO; split only when needed and verify that concatenation restores every byte.
if (( $(stat -c %s "$media/$iso") >= 2147483648 )); then
    split -b 1900M -d -a 2 "$media/$iso" "$stage/$iso.part"
    cat "$stage/$iso.part"* | cmp - "$media/$iso"
    iso_note="The signed ISO is split because of GitHub's asset limit. Download all $iso.part* files and reassemble with: \`cat $iso.part* > $iso\`."
else
    ln "$media/$iso" "$stage/$iso" || cp "$media/$iso" "$stage/$iso"
    iso_note="Download the signed $iso."
fi
for f in "$stage"/*; do
    (( $(stat -c %s "$f") < 2147483648 )) || die "asset too large: ${f##*/}"
done
cat > "$tmp/notes" <<NOTES
# TuxOS Alpha 1 – $version

First public AMD64 UEFI alpha: Debian Sid, KDE Plasma, immutable dm-verity system
with encrypted systemd-homed user storage, and signed A/B system updates.
This build passed the automated installation, boot, update and rollback tests
on QEMU VirtIO, SATA and NVMe. Physical PCs and VirtualBox are not yet
comprehensively qualified: use a spare device or a disposable VM first.

**The installer erases the selected entire disk.** Back up your data, disconnect
unrelated drives, review the displayed drive and confirm it independently.
Legacy BIOS and ARM are not supported. The custom EFI signing certificate is
not enrolled in factory Secure Boot databases: with Secure Boot enabled a
standard PC may refuse to start the ISO. No automatic firmware-key changes.

$iso_note

Verify the reconstructed ISO against ISO-SHA256SUMS (signature ISO-SHA256SUMS.sig)
and independently compare the certificate fingerprint with the repository
ota/signing.fingerprints. The OTA manifest SHA256SUMS and SHA256SUMS.gpg use
the pinned TuxOS Ed25519 key. Regular OTA feed: the ota-amd64 release.
The first feed matches this first image; a later higher version is required
before an installed system will offer an update.

Commit: $GITHUB_SHA
NOTES
# Create a draft, upload every asset, verify uploaded server digests before
# making it public. A failure leaves a draft, never a partial public feed.
gh release create "$tag" -R "github.com/$repo" --target "$GITHUB_SHA" --draft --prerelease \
    --title "TuxOS Alpha 1 ($version)" --notes-file "$tmp/notes"
gh release upload "$tag" -R "github.com/$repo" "$stage"/*
gh api --hostname github.com --paginate "repos/$repo/releases" --jq ".[] | select(.tag_name==\"$tag\") | .id" > "$tmp/release-id"
release_id=$(cat "$tmp/release-id")
[[ "$release_id" =~ ^[0-9]+$ ]] || die 'draft release ID missing'
gh api --hostname github.com --paginate "repos/$repo/releases/$release_id/assets?per_page=100" --jq '.[] | [.name,.size,.digest,.state] | @tsv' > "$tmp/server-assets"
python3 - "$stage" "$tmp/server-assets" <<'PY'
import hashlib,sys
from pathlib import Path
stage=Path(sys.argv[1]); expected={p.name:p for p in stage.iterdir()}
for line in Path(sys.argv[2]).read_text().splitlines():
    name,size,digest,state=line.split("\t")
    p=expected.pop(name)
    with p.open("rb") as f:
        local=hashlib.file_digest(f,"sha256").hexdigest()
    if int(size)!=p.stat().st_size or digest!="sha256:"+local or state!="uploaded":
        raise SystemExit("Asset verification failed: "+name)
if expected:
    raise SystemExit("Missing uploaded assets")
PY
gh release edit "$tag" -R "github.com/$repo" --draft=false --prerelease
# Check that the normal feed really serves the signed manifest, and that all
# referenced full resources are reachable; compare public metadata bytewise.
feed="https://github.com/$repo/releases/download/$tag"
for name in SHA256SUMS SHA256SUMS.gpg ISO-SHA256SUMS ISO-SHA256SUMS.sig; do
    curl --proto '=https' --proto-redir '=https' --retry 6 --retry-all-errors -fsSL "$feed/$name" -o "$tmp/public-$name"
    cmp "$tmp/public-$name" "$stage/$name"
done
gpgv --keyring "$keyring" "$tmp/public-SHA256SUMS.gpg" "$tmp/public-SHA256SUMS"
for name in "tuxos_$version.usr.raw" "tuxos_$version.verity.raw" "tuxos_$version.efi"; do
    curl --proto '=https' --proto-redir '=https' --retry 6 --retry-all-errors -fsSLI "$feed/$name" >/dev/null
done
# Also check the actual public installer download, not an expiring CI artifact.
for f in "$stage"/"$iso"*; do
    [[ -f "$f" ]] || die 'ISO release asset missing'
    curl --proto '=https' --proto-redir '=https' --retry 6 --retry-all-errors -fsSLI "$feed/${f##*/}" >/dev/null
done
echo "Published and verified: https://github.com/$repo/releases/tag/$tag"
