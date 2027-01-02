# Infinity Cave — 26.3 self-patched fork

> **⚠ AI SLOP NOTICE:** The patch chain (Python scripts in `patch_chain/`, no JDK needed) and
> this fork's maintenance were produced by an AI agent using **Qwen local AI models**. The
> underlying mod is Frozeh's (LGPLv3); the 26.3 port patches should be treated as **AI slop** —
> proven on the server, not hand-polished.

A fork of **Infinity Cave 0.92** (Fabric), patched to run on **Minecraft 26.3** with a Python
patch chain — no JDK required.

> **➡ PICK THE OFFICIAL 26.3 BUILD WHEN YOU CAN.** Since **December 9th** there is an **official
> 26.3 version** of Infinity Cave published by Frozeh — use **that** as your first choice. This
> repo's patched jar was built while no official 26.3 build existed (it predates the official
> release) and is kept here for provenance, for servers already running it, and as a fallback.

| | |
|---|---|
| Upstream | [Frozeh/infinity-cave](https://github.com/Frozeh/infinity-cave) · Modrinth `DEq97NAA` · CurseForge project **951204** · LGPLv3 |
| Base | `infinity-cave-0.92+26.3-fabric.jar` (official 0.92 jar + patch chain) |
| Build | **v13** — deployed on our server 2026-11-28, approved |
| md5 | `804312819a87ce78c1141d3d9f50d92a` |
| File | `mods/infinity-cave-0.92+26.3-fabric.jar` (7.7 MB) |

The mod's datapack is **embedded in the jar** (`resourcepacks/infinity-cave/` and
`resourcepacks/infinity-cave-terralith/` — 6362 entries total). Nothing else needs to be shipped
alongside it.

## What the patch chain does

- **v10** (`patch_chain/patch_ic10_26.py`) — the 26.2→26.3 data-format migration: loot-table
  `TagEntry` renames, provider-slot conversions, predicate/advancement codec changes, mcfunction
  syntax (`item modify` → `type:`, particle string form, loot condition objects).
- **v12** (`patch_chain/patch_ic12_26.py`) — two silent-data-loss fixes found by JVM codec
  round-tripping: exact-value predicates (`{"exact":N}` → bare number, 94 sites) and score-provider
  `scale` → `floor_div` equivalents (202 sites).
- **v13** (`patch_chain/patch_ic13_26.py`) — layers on v12:
  - **P7**: sulfide-caves biome `water_color` → vanilla blue (`4159204` / `#3f76e4`); IC's green
    grass/foliage (`3866396`) kept. Applied to **both** `infinity-cave` and `infinity-cave-terralith`
    variants.
  - **P8**: `toxic_water.mcfunction` reduced to revoke-only — the poison effect is muted, the
    advancement trigger still fires.

`patch_chain/classfile.py` is the shared Java class-file parser all scripts use. The scripts are
reference material for how each patch was made; superseded intermediate jars (v11, v12 archive, etc.)
are not in this repo.

## Datapack fixes (`datapack-fixes/`)

Fixes shipped as **separate override datapacks** (they ride on top of the mod's embedded
datapack — they are not baked into the jar).

### `ic_return_fix` — return-mechanic item handling (26.3)

The mod's embedded `return` path was built against 26.2 data formats and broke on 26.3. This
override pack corrects it without touching the jar:

- `set_item.mcfunction` / `set_item_off.mcfunction`: the broken item-modify
  `{"function": "minecraft:set_components", ...}` form → the 26.3 `{"type": ...}` form.
- `check.mcfunction`: rewrites the slot restore so each slot is routed by whether it carries
  components — with components → the fixed `set_item`/`set_item_off`, without → the new
  `_plain` variants (`set_item_plain` / `set_item_off_plain`), which do a bare
  `$item replace` and don't fail on component-less stacks.
- `delayed_conditional_1t.mcfunction`: unchanged from the jar (kept for completeness).

Installed on the server as `world/datapacks/ic_return_fix` (overrides the mod's embedded pack).
Live `pack.mcmeta` is `min_format/max_format 121`.

### `molten_hammer_fix` — standalone spawn table for the molten hammer (fight-club era fix)

The molten hammer item is a `minecraft:music_disc_11` base with IC custom data, which originally
made it **jukebox-playable**. This pack defines a `molten_hammer:molten_hammer` loot table that
strips `jukebox_playable` (via the `!jukebox_playable` component), created for the fight-club
context.

**Status note (2027-01-02):** the official 26.3 build (0.92+26.3) already carries the identical
component set — the strip is in-jar — so this override is **redundant for drops** (the hammer
works without it) and remains only as a shorter standalone spawn id:
`/loot give @s molten_hammer:molten_hammer`. Kept for reference and for the fight-club/boss-arena
rework, which will run on 26.4 (the 0.93 base already contains the strip too).

## Known bugs & deviations from upstream

1. **Toxic ooze (worked around, not fixed).** In sulfide caves the toxic-water *effect* reaches far
   beyond the visible radius of the liquid, poisoning players who aren't touching it. Instead of
   fixing the radius, toxicity was pulled entirely (P8: poison muted) and the water tint changed to
   normal vanilla blue to match (P7) — with the water no longer toxic, green water made no sense.
   The underlying effect-radius bug is still unfixed upstream-style.
2. **Sneezer `toxic_cloud` (poison 5) and `acid_shield` (poison 10) are deliberately left live** —
   only the standing-in-water toxic effect was muted. **Closed (2027-01-01):** all three poison
   mechanics work fine on the server; keep them as-is.
3. **Other bugs may exist** — we haven't found them all; the fork is boot-proven on our server but
   not exhaustively tested.
4. **Not in any future upstream build:** the P7/P8 preferences above. If an official 26.3+ build ever
   lands (watch CurseForge 951204 / Modrinth), diff it against v13 before adopting — v13 carries
   these deviations on purpose.

## 26.4 status

A 26.4 port is in progress separately (upstream 0.93 ships as a datapack-only release; our v13
preferences must be re-applied to it). It will land on the **`26.4` branch** of this repo.