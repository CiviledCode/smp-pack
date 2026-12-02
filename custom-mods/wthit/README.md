# WTHIT: transient formatter-cache compatibility patch

This unofficial WTHIT `8.21.1+grxm.1` fixes the WTHIT/Inline tooltip exception without changing Inline, removing content mods, or resetting user configuration. It is distributed through the repository's managed client update; publication does not imply live-server deployment. The separate EMI → Backpacked → Framework replay-viewer crash is outside this patch.

## Why the exception happens

WTHIT 8.21.1's `WailaConfig.Formatter` caches Minecraft text `Style` objects in a private final `styles` map. The cache was not transient, so WTHIT's Gson-based configuration handling serialized it alongside actual tooltip preferences. Existing `config/waila/waila.json5` contains cached styles with Minecraft's implementation field names, but without Inline's added `components` field.

On reload, Gson allocates those `Style` objects without invoking their parameterized constructor. Inline's field initializer never runs. When WTHIT applies a cached style, Inline's style-inheritance/color-copy hooks reach `keepData` and dereference the missing map. That reproduces the supplied `Cannot invoke "java.util.Map.keySet()" because "this.components" is null` exception. Deleting the cache alone is temporary: an unpatched WTHIT can save it again.

The fix is to mark only `WailaConfig.Formatter.styles` as `transient`. Gson then ignores legacy saved cache entries and does not write new ones. The formatter's normal constructor still initializes an empty concurrent map, and WTHIT rebuilds styles through Minecraft's APIs. Tooltip preferences remain persistent. No migration script or deletion of a player's config is necessary.

## Build and provenance

Run from the repository root with Python 3.11+ and network access:

```sh
python3 custom-mods/wthit/build.py
packwiz refresh
python3 scripts/verify-pack.py
```

`build.py` downloads the exact upstream [WTHIT 8.21.1 Fabric artifact](https://cdn.modrinth.com/data/6AQIaxuO/versions/ot3ZTp9V/wthit-1.20.1-fabric-8.21.1.jar) and rejects a SHA512 mismatch before editing. It parses the class file's constant pool and field table, requires exactly the expected private-final `styles: java.util.Map` field, then adds `ACC_TRANSIENT`. This is a binary access-flag patch, not a decompile/recompile: method bodies, resources, and unrelated classes retain their exact upstream bytes. `fabric.mod.json` receives the unofficial version suffix; `GRXM-PATCH.txt` supplies attribution, modification notice, source and license links. The upstream source is [badasintended/wthit](https://github.com/badasintended/wthit); the artifact declares [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), which continues to apply. This is not an upstream-endorsed release.

The output is `mods/wthit-1.20.1-fabric-8.21.1+grxm.1.jar`, SHA256 `c66b0a0b23773a242476e8ce028f78980f8bbd8e3769561581c5b925484ab632`. Two builds produced that same digest in the verified environment. It is directly indexed by packwiz for both sides, replacing `mods/wthit.pw.toml`. Keep exactly one WTHIT JAR; dependency installation can reintroduce the official definition, just as it can for the custom Hex Casting build. A manually added old copy may need removal while the instance is closed.

## Regression and acceptance

The retained integration harness requires a disposable, already materialized full-pack server using Minecraft 1.20.1, Fabric Loader 0.19.5, Java 17, Inline 1.2.2, and original WTHIT 8.21.1. It uses that template's launcher/libraries and copies its mod set into fresh scratch directories; it never starts the template or reads a production world. `TMPDIR` must point to a writable scratch directory. Pass the template and JDK paths explicitly:

```sh
python3 custom-mods/wthit/test.py --server-template /path/to/scratch/materialized-server --java-home /path/to/jdk-17
```

The Java test runs inside real Fabric JVMs with the actual Inline mixins and WTHIT formatter. Its fixture retains the legacy cache representation from the shipped config. Original WTHIT must fail through `Inline.keepData` with the observed null-map exception; the patched artifact must format block/entity names in white, initialize Inline state normally, omit the cache from saved JSON, retain a custom formatter preference, and survive three save/reload cycles. Additional assertions preserve Inline component data through text formatting and parent inheritance. The test initializer exits before opening a server port or creating a world. This is a headless formatting/configuration regression, not an on-screen HUD or replay acceptance test.

Verified original-failure/patched-success evidence for the final artifact: `/home/civ/.hermes/cache/scratch/wthit-cache-regression.5ymoiy1t/results.json`. Fresh full-pack client/server installation and unchanged repeat updates passed with exactly one patched WTHIT each (86 client JARs, 65 server JARs). All 85 unrelated client and 64 unrelated server JAR hashes matched the prior materialized release. Upgrading a copied managed client removed the original WTHIT JAR and a second update passed unchanged. Distribution proof: `/home/civ/.hermes/cache/scratch/wthit-distribution.6suwsc6l/results.json`; its loopback mirror was temporary, not a public endpoint.

The operator subsequently reported that the local client fix worked and authorized publication. That report confirms local user acceptance, but does not independently establish every suggested normal-play, restart and replay test step. Do not replace JARs in a running JVM: Save and Quit normally, close the client, update, then relaunch. Live-server installation remains a separate operation.
