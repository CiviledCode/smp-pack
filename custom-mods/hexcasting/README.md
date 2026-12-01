# Hex Casting: local Rechiseled compatibility build

This is an unofficial Fabric 1.20.1 build of Hex Casting 0.11.4. It applies the resource-loading fix proposed by SuperMartijn642 in [HexMod PR 1339](https://github.com/FallingColors/HexMod/pull/1339), addressing the [Rechiseled join failure](https://github.com/SuperMartijn642/Rechiseled/issues/179). Hex Casting's cancellable return injection can prevent Rechiseled's recipe-loading continuation from running; `ModifyReturnValue` allows both transformations to compose. Do not suppress the exception or remove Rechiseled's content as a workaround.

## Source and build

The base is upstream tag `v0.11.4`, commit `6b64165be30b3ed130c01eb74519bfd68247b762`, not the PR's entire development branch. `rechiseled-compat.patch` contains the PR's exact Java change (PR commit `c8b15418dc3bd2c4859e102e02c669075f29203d`), changes the version to `0.11.4+grxm.1`, and includes upstream's MIT `LICENSE.txt` in the built JAR. There are no other source changes.

With Git, a Java 17 JDK, Python 3.11+, packwiz, and network access to upstream Gradle/Maven repositories:

```sh
JAVA_HOME=/path/to/jdk-17 PATH=/path/to/jdk-17/bin:$PATH bash custom-mods/hexcasting/build.sh
```

The script clones the pinned source into a new scratch directory, applies the checked patch, builds `:Fabric:remapJar`, installs the production JAR under `mods/`, and refreshes/verifies the packwiz index. It leaves the build tree for inspection. Configuration-on-demand avoids configuring the unrelated Forge project. Build dependencies remain upstream's original declarations; a pinned source and patch do not guarantee bit-identical output if external snapshots or dynamic dependencies change.

## Local delivery and testing

`mods/hexcasting-fabric-1.20.1-0.11.4+grxm.1.jar` is a direct, hash-indexed pack payload, not a Modrinth-managed metafile. The official `mods/hex-casting.pw.toml` entry is removed so updates cannot reinstall an additional official copy. Required libraries remain in their existing packwiz entries. Direct payload delivery resolves relative to the served pack URL, so it works with the local root HTTP server without a hardcoded localhost download URL or a GitHub push. The source/patch directory is excluded from the game index by `.packwizignore`.

Adding Hex Casting addons through packwiz can reintroduce the official Modrinth dependency because the custom JAR has no Modrinth update metadata. Hexodus declares that dependency. After adding addons, check that `mods/hex-casting.pw.toml` has not returned; remove that duplicate definition and refresh before launching. Having both JARs installed does not ensure Fabric selects the patched version: an observed failed launch selected official `0.11.4` despite the patched JAR also being present. Confirm the loaded version in the startup log, not just the custom file's presence. ReplayMod's recording/disconnect exceptions after the Rechiseled join failure do not by themselves establish a ReplayMod incompatibility.

Release 1.8.0 uses Minecraft 1.20.1, Java 17, and Loader 0.19.5. The Kotlin dependency requires Loader >=0.19.5; packwiz does not change an existing MultiMC instance's loader component. The normal import ZIP selects 0.19.5 for new instances; existing players must change that component manually. Coordinated publication and the server runtime migration are described in the repository README.

Exit the test client normally before relaunching its updater. Confirm there is exactly one Hex Casting JAR and that the loaded version is `0.11.4+grxm.1`. The updater should remove the previously managed official JAR; a manually installed/unmanaged duplicate may need manual removal. Verify a new singleplayer world loads, Rechiseled's chisel lists and converts recipes, basic Hex Casting works, and save/quit/rejoin succeeds. Existing worlds and the running client must not be modified for distribution verification. Compilation and installation checks alone do not establish gameplay compatibility; runtime acceptance belongs to the local test instance.

## Verified artifact and limits

The Java 17 Fabric remap build passed. The JAR version, intermediary-mapped patched class, `ModifyReturnValue` annotation, ZIP integrity, and retained upstream license were inspected. SHA256: `1954369bbb5994a595193d3a671ecf6a9056156f136d5455af99a8f3eca2bd34`.

A focused disposable instance using the actual packwiz bootstrap passed official-mod installation, upgrade to the direct custom JAR, and an unchanged repeat run. The old managed official JAR was removed, leaving exactly one Hex Casting JAR with matching bytes. The actual root HTTP server's manifest/index/JAR hash chain was read back successfully. This is distribution verification, not a full-pack game launch or proof of the Rechiseled/Hex Casting gameplay fix. The existing MultiMC process was left untouched.

The operator subsequently confirmed normal world joining, replay recording, and replay playback with the patched build. Opening an inventory-related screen during playback exposed a separate Backpacked/Framework configuration-lifecycle failure through EMI; it is not fixed by this patch. Release 1.8.0 was authorized with that known limitation and broader new-mod gameplay/authenticated multiplayer checks outstanding. Preserve Backpacked and Rechiseled in existing saves.
