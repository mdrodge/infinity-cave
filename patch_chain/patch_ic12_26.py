#!/usr/bin/env python3
"""Infinity Cave v10.1 -> v12 for MC 26.3. Two silent-data-loss fixes found by
JVM codec round-tripping (boot logs cannot see either — both PARSE fine).

A. exact-value predicates (my v7 bug). IntRangePredicate.CODEC = either(POINT, LINE)
   and LINE only accepts min/max, so {"exact":N} parses as an UNBOUNDED Line whose
   test() returns true for EVERY value (verified in a real 26.3 JVM: matches
   0,1,10,35999,36000,36001,70000). Consequence: every exact-score advancement is
   permanently true; tick-triggered ones revoke+grant every tick -> the reported
   "[Infinity Cave] Repel ran out!" chat spam, mob-spawn suppression stuck on,
   hit_match/defiance always firing. 26.3's exact form is a BARE NUMBER -> Point
   (matches ==N only). 94 sites in 16 files.

B. score-provider `scale` (upstream IC bug on 26.3). 26.2 ScoreboardValue had
   (target, score, scale:float); 26.3 ScoreboardValue is an INT provider with
   (target, score, fallback) — `scale` is simply dropped, so every "x * 0.05"
   became "x * 1". Faithful 26.3 equivalent of scale=1/n is
   {"type":"minecraft:floor_div","left":<score>,"right":n} (both floor); scale=1
   is the identity, so the key is just removed. 202 sites.

Untouched on purpose: predicate/weapons/*{"nbt":"{ic:...}"} — 26.3 drops `nbt`
from item predicates (becomes {} = any item in that slot), but 26.2 already
ignored it AND nothing in the pack references those 6 predicates (dead files),
so rewriting them would change behaviour without fixing anything.
"""
import zipfile, json, sys, math

def fix_exact(o, st):
    if isinstance(o, dict):
        t = str(o.get('type') or '')
        if t.endswith('value_check') and isinstance(o.get('test'), dict) and set(o['test']) == {'exact'}:
            o['test'] = o['test']['exact']; st['exact'] += 1
        for v in o.values(): fix_exact(v, st)
    elif isinstance(o, list):
        for v in o: fix_exact(v, st)

def fix_scale(o, st):
    if isinstance(o, dict):
        t = str(o.get('type') or '')
        if t.endswith('score') and 'scale' in o:
            sc = o.pop('scale'); st['scale'] += 1
            if sc == 1:
                pass                                   # identity
            else:
                n = 1 / sc
                if abs(n - round(n)) > 1e-9 or round(n) < 1:
                    raise SystemExit('unsupported scale %r (26.3 int providers need 1/scale to be an integer >=1)' % sc)
                o2 = {'type': 'minecraft:floor_div', 'left': dict(o), 'right': int(round(n))}
                o.clear(); o.update(o2); st['div'] += 1
        for v in o.values(): fix_scale(v, st)
    elif isinstance(o, list):
        for v in o: fix_scale(v, st)

def build(inp, outp):
    zin = zipfile.ZipFile(inp); st = {'exact': 0, 'scale': 0, 'div': 0}
    files = set()
    with zipfile.ZipFile(outp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for nm in zin.namelist():
            raw = zin.read(nm)
            if nm.endswith('.json') and (b'"exact"' in raw or b'"scale"' in raw):
                d = json.loads(raw)
                fix_exact(d, st); fix_scale(d, st)
                if st['exact'] or st['scale']:
                    files.add(nm); raw = json.dumps(d, separators=(',', ':')).encode()
            zout.writestr(nm, raw)
    return st, sorted(files)

if __name__ == '__main__':
    st, files = build(sys.argv[1], sys.argv[2])
    print('exact->bare-number sites: %d ; scale keys removed: %d ; floor_div wrappers: %d ; files changed: %d'
          % (st['exact'], st['scale'], st['div'], len(files)))
    for f in files[:20]: print('  ', f.replace('resourcepacks/infinity-cave/data/infinity_cave/', 'ic/'))
