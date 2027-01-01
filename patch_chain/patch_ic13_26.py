"""Infinity Cave patch v13 for Minecraft 26.3 (layered on v12).

P7  Sulfide-caves biome: water back to VANILLA BLUE, everything else left as IC designed it.

Mat's decision (2026-11-18): the toxic-water *poison* stays muted (P8 below) but the biome
must keep IC's own colour scheme - the only deviation from the mod is the water tint, which
is the base game's blue because the toxic green made the caves unreadable.

v12 shipped unchanged IC values: water/foliage/grass all 3866396 (0x3aff1c acid green).
Session 12's stop-gap world datapack had neutralised ALL THREE to vanilla (water 4167012,
grass/foliage 8369729) - that over-reached, so this patch restores IC's green for grass and
foliage and sets ONLY the water to vanilla's #3f76e4 = 4159204.

  P7  resourcepacks/{infinity-cave,infinity-cave-terralith}/data/infinity_cave/worldgen/biome/
      sulfide_caves.json : "water_color": 3866396 -> 4159204  (foliage/grass untouched)
  P8  resourcepacks/{...}/data/infinity_cave/function/mechanics/sulfide_caves/toxic_water.mcfunction
      : drop 'effect give @s poison 3 1 true', keep the 'advancement revoke @s only ...' line
      so the trigger still fires (sneezer/toxic_cloud and acid_shield mechanics stay live).

Usage: python3 patch_ic13_26.py <v12.jar> <out.jar>   (run from this folder)
"""
import sys, zipfile, json

WATER_VANILLA = 4159204          # 0x3f76e4, the value vanilla 26.3 uses in 50 biomes
IC_GREEN = 3866396               # 0x3aff1c, IC's own water/foliage/grass tint
REVOKE_LINE = 'advancement revoke @s only infinity_cave:mechanics/sulfide_caves/enter_toxic_water'

BIOMES = ['resourcepacks/infinity-cave/data/infinity_cave/worldgen/biome/sulfide_caves.json',
          'resourcepacks/infinity-cave-terralith/data/infinity_cave/worldgen/biome/sulfide_caves.json']
FUNCS = ['resourcepacks/infinity-cave/data/infinity_cave/function/mechanics/sulfide_caves/toxic_water.mcfunction',
         'resourcepacks/infinity-cave-terralith/data/infinity_cave/function/mechanics/sulfide_caves/toxic_water.mcfunction']


def patch_biome(raw):
    d = json.loads(raw)
    e = d['effects']
    assert e['water_color'] == IC_GREEN, 'unexpected water_color %r' % e['water_color']
    assert e['foliage_color'] == IC_GREEN and e['grass_color'] == IC_GREEN, 'unexpected foliage/grass'
    e['water_color'] = WATER_VANILLA
    return (json.dumps(d, indent=2) + '\n').encode()


def patch_func(raw):
    text = raw.decode()
    assert REVOKE_LINE in text, 'revoke line missing - IC layout changed?'
    out = REVOKE_LINE + '\n'
    return out.encode()


def build(inp, outp):
    zin = zipfile.ZipFile(inp)
    done = {}
    with zipfile.ZipFile(outp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            data = zin.read(it.filename)
            if it.filename in BIOMES:
                data = patch_biome(data)
                done['biome:' + it.filename] = data
                print('P7 %-62s water_color -> %d (#%06x)' % (it.filename.split('/')[-1], WATER_VANILLA, WATER_VANILLA))
            elif it.filename in FUNCS:
                data = patch_func(data)
                done['func:' + it.filename] = data
                print('P8 %-62s poison dropped, revoke kept' % it.filename.split('/')[-1])
            zout.writestr(it, data)
    if len(done) != 4:
        sys.exit('FATAL: expected 4 patched entries, got %d' % len(done))
    # re-open and verify what actually landed
    zc = zipfile.ZipFile(outp)
    for n in BIOMES:
        e = json.loads(zc.read(n))['effects']
        assert e == {'water_color': WATER_VANILLA, 'foliage_color': IC_GREEN, 'grass_color': IC_GREEN}, e
        assert 'fog_color' not in e and 'sky_color' not in e and 'water_fog_color' not in e
    for n in FUNCS:
        t = zc.read(n).decode()
        assert 'poison' not in t and REVOKE_LINE in t, repr(t)
    print('v13 verified: water #3f76e4, grass/foliage IC #3aff1c, fog/sky untouched, poison muted, revoke kept')


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
