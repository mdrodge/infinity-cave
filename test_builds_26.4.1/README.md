# 26.4.1 Test Build — Infinity Cave 0.93+26.4.1

| | |
|---|---|
| **File** | `infinity-cave-0.93+26.4.1-fabric.jar` (7.61 MB) |
| **md5** | `ba9ddfec3940abf405b4a5615141ba3a` |
| **Minecraft** | 26.4.1 |
| **Loaded on** | `.147` test server `mc-test-264` (Fabric 26.4.1-0.20.1), clean full boot, world saved |

## What this jar is

A **test build** of Infinity Cave running on Minecraft 26.4.1 — the newest 26.4.x IC build
found in the test server's `mods/` folder. Kept on GitHub as visible work, a backup, and a
provenance reference for the upcoming single-file 26.4.1 release.

## Verified in-jar (checked directly against the jar)

- Molten Hammer loot tables (`infinity_cave:refs/weapons/molten_hammer`) — the `jukebox_playable`
  entry is **already stripped** in both the normal and Terralith resourcepack sections
  (the fix that motivated `molten_hammer_fix` on 26.3).
- `technical/return/*` functions use the 26.4.1 component form (`minecraft:set_components`,
  `"type"` component) — consistent with the `ic_return_fix` direction.
- Embeds two resourcepacks (`infinity-cave`, `infinity-cave-terralith`), each with its own
  `pack.mcmeta`.

## Provenance note

The exact derivation chain of this particular jar is not documented (it predates the logging
that covers the 26.3 patch work). It is distinct from `infinity-cave-0.93+26.4-fabric.jar`
(md5 `5193851db6bc0f49ec62e99c8f2b2dfb`) referenced in the main README. Treat this jar as a
**reference test build**, not the definitive 26.4.1 release.

## Status

Test build — **not** the final single-file release. The single-file 26.4.1 build will fold in
the remaining datapack fixes (`ic_return_fix`, `molten_hammer_fix`, boss_arena/fight_club
fixes) and go to Modrinth with full release notes once verified.

*Built with the help of an AI assistant (OpenHands).*
