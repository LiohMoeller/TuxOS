#!/bin/bash
# Publish ONLY the first regular AMD64 alpha, from a successful signed main build.
# No private signing material or extra build is used here.
set -euo pipefail
source ota/verify-build.sh
# First publication must never replace an existing release or tag.
release_tags=$(gh api --hostname github.com --paginate "repos/$repo/releases" --jq '.[].tag_name')
git_tags=$(gh api --hostname github.com --paginate "repos/$repo/tags" --jq '.[].name')
if grep -Fxq "$tag" <<<"$release_tags" || grep -Fxq "$tag" <<<"$git_tags"; then
    die 'initial release or tag already exists; do not overwrite it'
fi

stage="$tmp/assets"
mkdir "$stage"
for name in "tuxos_$version.usr.raw" "tuxos_$version.verity.raw" "tuxos_$version."{linux,initrd,conf} SHA256SUMS SHA256SUMS.gpg; do
    ln "$ota/$name" "$stage/$name" || cp "$ota/$name" "$stage/$name"
done
cp "$keyring" "$stage/update-key.gpg"
for name in build.json changes.txt commit.txt packages.tsv package-origins.tsv test.pem update.fingerprint; do
    cp "$media/$name" "$stage/$name"
done
cp "$media/SHA256SUMS" "$stage/ISO-SHA256SUMS"
cp "$media/SHA256SUMS.sig" "$stage/ISO-SHA256SUMS.sig"
# Publish one directly bootable ISO. Never silently split or substitute an
# expiring CI artifact. Fail before creating a draft if the image cannot fit.
(( $(stat -c %s "$media/$iso") < 2147483648 )) || die 'ISO exceeds the single GitHub Release asset limit'
ln "$media/$iso" "$stage/$iso" || cp "$media/$iso" "$stage/$iso"
for f in "$stage"/*; do
    (( $(stat -c %s "$f") < 2147483648 )) || die "asset too large: ${f##*/}"
done
python3 tools/release-notes "$media/$iso" "$tag" >"$tmp/notes"
# Create a draft, upload every asset, verify uploaded server digests before
# making it public. A failure leaves a draft, never a partial public feed.
gh release create "$tag" -R "github.com/$repo" --target "$GITHUB_SHA" --draft --prerelease \
    --title "TuxOS $version · AMD64 UEFI · Debian Secure Boot" --notes-file "$tmp/notes"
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
for name in "tuxos_$version.usr.raw" "tuxos_$version.verity.raw" "tuxos_$version."{linux,initrd,conf}; do
    curl --proto '=https' --proto-redir '=https' --retry 6 --retry-all-errors -fsSLI "$feed/$name" >/dev/null
done
# Also check the actual public installer download, not an expiring CI artifact.
for f in "$stage"/"$iso"*; do
    [[ -f "$f" ]] || die 'ISO release asset missing'
    curl --proto '=https' --proto-redir '=https' --retry 6 --retry-all-errors -fsSLI "$feed/${f##*/}" >/dev/null
done
echo "Published and verified: https://github.com/$repo/releases/tag/$tag"
