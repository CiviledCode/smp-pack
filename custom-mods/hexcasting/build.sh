#!/usr/bin/env bash
# Build the pinned 1.20.1 Fabric fork; do not publish or modify a running instance.
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
root=$(cd -- "$here/../.." && pwd)
revision=6b64165be30b3ed130c01eb74519bfd68247b762
work=$(mktemp -d "${TMPDIR:-$HOME/.hermes/cache/scratch}/hexcasting-build.XXXXXXXX")
printf 'Build source: %s\n' "$work"
git clone --no-checkout https://github.com/FallingColors/HexMod.git "$work/source"
git -C "$work/source" checkout --detach "$revision"
git -C "$work/source" apply --unidiff-zero --check "$here/rechiseled-compat.patch"
git -C "$work/source" apply --unidiff-zero "$here/rechiseled-compat.patch"
(
    cd -- "$work/source"
    ./gradlew :Fabric:remapJar --configure-on-demand --no-daemon --console=plain --max-workers=2
)
artifact="$work/source/Fabric/build/libs/hexcasting-fabric-1.20.1-0.11.4+grxm.1.jar"
test -f "$artifact"
install -m 644 "$artifact" "$root/mods/hexcasting-fabric-1.20.1-0.11.4+grxm.1.jar"
(cd -- "$root" && packwiz refresh && python3 scripts/verify-pack.py)
printf 'Installed custom JAR; restart the test instance to load it.\n'
