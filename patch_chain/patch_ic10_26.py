#!/usr/bin/env python3
"""Infinity Cave 0.92 -> MC 26.3 patcher v10 (chains v8b jar).

v9 regressed vs v8b on three families (15 NEW breakages, proven by
boot3(v8b)=507 vs boot4(v9)=72 element diff).  v10 = v8b + ONLY the
transforms proven correct by probes p5/p7/p8 against the offline 26.3
harness.  Probe-proven rules:

KEPT from v9 (proven):
 1. provider slots reject untyped {min,max}: convert to
    {"type":"minecraft:uniform",min,max} ONLY inside enclosing loot
    functions/fields: set_count.count, set_damage.damage,
    enchant_with_levels.levels, set_enchantments.enchantments[*],
    pool rolls/bonus_rolls.  Nested {min:{min,max}} -> flatten
    (min=deep-min of min, max=deep-max).  MinMaxBounds slots
    (scores, position.y, damage.taken/dealt, advancement enchantment
    levels, entity predicates) KEEP bare {min,max} -> untouched.
 2. random_chance.chance score nodes -> float provider: score is not a
    context_FLOAT_provider (ints have it, floats do not).
    {"type":"minecraft:score",...,"scale":s} becomes
    {"type":"minecraft:mul","inputs":[{"type":"minecraft:from_int",
      "input":{"type":"minecraft:score","target":..,"score":..,
               "fallback":{"type":"minecraft:constant","value":0}}},
      {"type":"minecraft:constant","value":s}]}   (p7 ch_mul PASSED)
    Int-provider score slots (int_value_check value, stew duration) are
    untouched: int 'score' provider exists, unknown 'scale' is ignored
    (p7 sc_obj/sc_bare + boot4 evidence).
 3. Top-level registry arrays: predicate/*.json -> {"type":
    "minecraft:all_of","terms":[...]} (p7 pa_a); item_modifier/*.json ->
    {"type":"minecraft:sequence","functions":[...]} (p7 sq_a).  Inner
    objects keep "condition"/"type" keys as-is (p7 passed unmodified).
 4. Advancement single-condition slots player/entity/location/
    target_entity: [] -> DROP, [x] -> x, [a,b] -> all_of terms
    (Optional<Holder<LootItemCondition>>; p7 + boot4 'player:{}' fail).
 5. EntityPredicate slots (same 4 keys + effects_changed.source) wrapped
    {"type":"minecraft:entity_properties","entity":"this","predicate":d}
    when bare minecraft:-key dicts (boot3 'No key type in MapLike';
    v9 proved wrap correct for entity/source; p7 ep/se tests).
 6. recipe_crafted recipe_id -> recipes[]; player_generates_container_loot
    loot_table -> loot_tables[] (trigger instance fields).
 7. damage-tag {id,expected} '#' prefixing extended to ALL json (v9 fixed
    sulfide_helmet this way; keep).

REVERTED from v9 (proven WRONG):
 - predicates->components rename (ItemPredicate key IS 'predicates';
   vanilla 26.3 silk_touch_nest uses it; caused all 11 enchantlet + 2
   attribute advancement breakages)
 - damage.source_entity/direct_entity/direct_projectile wrapping (they
   are bare entity sub-predicate maps; caused 'Unknown registry key
   minecraft:predicate/min' errors)
 - entity_type '#' et_tag prefixing (p7 se_bare passes bare ids)
 - player:[] -> {} (invalid; must be omitted)
 - condition->type renames in loot/item_modifier interiors (unnecessary:
   v8b loot interiors only failed via provider slots; p7 en_cond passes
   with "condition" kept)

NEW in v10 (probe p8): attribute-modifier ENTRY display dispatch is an
enum codec with UNNAMESPACED keys: {"type":"minecraft:hidden"} ->
{"type":"hidden"}, minecraft:override -> override (default -> default).
Fixes 2 zombified_piglin loot tables + frostpaled_bow recipe.
NOTE: entry key is "type" for the attribute (both p8 branches confirmed
entry parsing); display fix alone resolves those 3 files.
"""
import zipfile, json, sys, io, collections

SRC8, DST = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ('/tmp/ic_v8.jar', '/tmp/ic_v10.jar')
stats = collections.Counter()

DT_TAGS = {'always_hurts_ender_dragons','always_kills_armor_stands','always_most_significant_fall',
 'always_triggers_silverfish','avoids_guardian_thorns','burn_from_stepping','burns_armor_stands',
 'bypasses_armor','bypasses_cooldown','bypasses_effects','bypasses_enchantments',
 'bypasses_invulnerability','bypasses_resistance','bypasses_shield','bypasses_wolf_armor',
 'can_break_armor_stand','damages_helmet','ignites_armor_stands','is_drowning','is_explosion',
 'is_fall','is_fire','is_freezing','is_lightning','is_player_attack','is_projectile',
 'mace_smash','no_anger','no_impact','no_knockback','no_wolf_retaliation','panic_causes',
 'panic_environmental_causes','sulfur_cube_with_block_immune_to','witch_resistant_to',
 'wither_immune_to'}

def _bound_ok(b):
    if isinstance(b, (int, float)):
        return True
    return (isinstance(b, dict) and 'type' not in b
            and all(_bound_ok(b.get(k)) for k in ('min', 'max') if k in b)
            and ('min' in b or 'max' in b))

def is_range(v):
    return (isinstance(v, dict) and 'type' not in v and 'weighted' not in v
            and ('min' in v or 'max' in v)
            and all(_bound_ok(v.get(k)) for k in ('min', 'max') if k in v))

def deep_bound(v, which):
    """flatten nested {min:{...}} / {max:{...}} to a number"""
    while isinstance(v, dict):
        v = v.get(which if which in v else ('min' if which == 'max' and 'min' in v else 'max'))
    return v

def ununiform(v):
    stats['num'] += 1
    out = {'type': 'minecraft:uniform'}
    for k in ('min', 'max'):
        if k in v:
            out[k] = deep_bound(v[k], k)
    return out

def load_ic_dt_tags(zf):
    out = set()
    for n in zf.namelist():
        if n.endswith('.json') and '/tags/damage_type/' in n:
            seg = n.split('/tags/damage_type/')[0].split('/')[-1]
            out.add(seg + ':' + n.split('/tags/damage_type/')[1][:-5])
    return out

IC_DT_TAGS = load_ic_dt_tags(zin_pre := None) if False else set()

def dt_tag(v):
    if not isinstance(v, str) or v.startswith('#'):
        return v
    if v in DT_TAG_ALL:
        return '#' + v
    bare = v.split(':', 1)[-1]
    if bare in DT_TAGS:
        return '#minecraft:' + bare
    cand = [t for t in IC_DT_TAGS if t.split(':', 1)[1] == bare]
    if cand:
        return '#' + cand[0]
    return v

def fix_dt_tags(o):
    if isinstance(o, dict):
        if 'id' in o and 'expected' in o and isinstance(o.get('id'), str):
            n = dt_tag(o['id'])
            if n != o['id']:
                o['id'] = n; stats['dttag'] += 1
        for v in o.values():
            fix_dt_tags(v)
    elif isinstance(o, list):
        for v in o:
            fix_dt_tags(v)

def is_entity_pred(d):
    return (isinstance(d, dict) and 'type' not in d
            and any(k.startswith('minecraft:') or k.startswith('infinity_cave:') for k in d))

def wrap_pred(d):
    stats['wrap'] += 1
    return {'type': 'minecraft:entity_properties', 'entity': 'this', 'predicate': d}

def cond_single(v):
    """[] -> None(drop); [a] -> a; [a,b] -> all_of; dict -> dict"""
    if isinstance(v, list):
        v = [x for x in v if x not in (None, {}, [])]
        if not v:
            stats['drop_empty'] += 1
            return None
        if len(v) == 1:
            v = v[0]
        else:
            stats['all_of'] += 1
            v = {'type': 'minecraft:all_of', 'terms': v}
    return v

def score_to_mul(v):
    scale = v.get('scale', 1)
    core = {k: val for k, val in v.items() if k not in ('scale', 'fallback')}
    core['fallback'] = {'type': 'minecraft:constant', 'value': 0}
    stats['score2mul'] += 1
    return {'type': 'minecraft:mul',
            'inputs': [{'type': 'minecraft:from_int', 'input': core},
                       {'type': 'minecraft:constant', 'value': scale}]}

def fix_chance_scores(o):
    if isinstance(o, dict):
        for k, v in list(o.items()):
            if k == 'chance' and isinstance(v, dict) and v.get('type') == 'minecraft:score':
                o[k] = score_to_mul(v)
            else:
                fix_chance_scores(v)
    elif isinstance(o, list):
        for v in o:
            fix_chance_scores(v)

PROV_KEYS = {'set_count': ('count',), 'set_damage': ('damage',),
             'enchant_with_levels': ('levels',), 'set_enchantments': None}

def fix_pools(d):
    for p in d.get('pools', []) if isinstance(d, dict) else []:
        if isinstance(p, dict):
            for k in ('rolls', 'bonus_rolls'):
                if is_range(p.get(k)):
                    p[k] = ununiform(p[k])
            fix_walk(p)

def fix_walk(o):
    if isinstance(o, dict):
        fnb = str(o.get('function') or o.get('type') or '').split(':')[-1]
        keys = PROV_KEYS.get(fnb) or ()
        for k in keys:
            if is_range(o.get(k)):
                o[k] = ununiform(o[k])
        if fnb == 'set_enchantments' and isinstance(o.get('enchantments'), dict):
            for ek, ev in list(o['enchantments'].items()):
                if is_range(ev):
                    o['enchantments'][ek] = ununiform(ev)
        if fnb == 'set_stew_effect' and isinstance(o.get('effects'), list):
            for e in o['effects']:
                if isinstance(e, dict) and is_range(e.get('duration')):
                    e['duration'] = ununiform(e['duration'])
        for v in o.values():
            fix_walk(v)
    elif isinstance(o, list):
        for v in o:
            fix_walk(v)

def fix_disp(o):
    """attribute_modifiers entry display dispatch: unnamespaced keys"""
    if isinstance(o, dict):
        am = o.get('minecraft:attribute_modifiers')
        if isinstance(am, list):
            for e in am:
                if isinstance(e, dict) and isinstance(e.get('display'), dict):
                    t = e['display'].get('type')
                    if isinstance(t, str) and t.startswith('minecraft:'):
                        e['display']['type'] = t.split(':', 1)[1]
                        stats['disp'] += 1
        for v in o.values():
            fix_disp(v)
    elif isinstance(o, list):
        for v in o:
            fix_disp(v)

def fix_loot(d):
    fix_pools(d)
    fix_walk(d)
    fix_chance_scores(d)
    fix_disp(d)
    fix_dt_tags(d)

SINGLE = ('player', 'entity', 'location', 'target_entity')

def fix_adv(d):
    for crit in (d.get('criteria') or {}).values():
        if not isinstance(crit, dict):
            continue
        cond = crit.get('conditions')
        if not isinstance(cond, dict):
            continue
        trig = crit.get('trigger', '')
        if trig == 'minecraft:recipe_crafted' and 'recipe_id' in cond:
            r = cond.pop('recipe_id')
            cond['recipes'] = r if isinstance(r, list) else [r]
            stats['recipes'] += 1
        if trig == 'minecraft:player_generates_container_loot' and 'loot_table' in cond:
            lt = cond.pop('loot_table')
            cond['loot_tables'] = lt if isinstance(lt, list) else [lt]
            stats['lts'] += 1
        for key in SINGLE:
            if key in cond:
                nv = cond_single(cond[key])
                if isinstance(nv, dict) and is_entity_pred(nv):
                    nv = wrap_pred(nv)
                if nv is None:
                    cond.pop(key)
                else:
                    cond[key] = nv
        if ('effects' in cond and 'source' in cond and isinstance(cond['source'], dict)
                and 'type' not in cond['source']):
            src = {(('minecraft:' + k) if (':' not in k and not k.startswith('$')) else k): v
                   for k, v in cond['source'].items()}
            cond['source'] = wrap_pred(src)
            stats['srcns'] += 1
        # nested condition dicts (all_of terms etc.) may hold bare entity preds too
        def nest(o):
            if isinstance(o, dict):
                if o.get('type') in ('minecraft:all_of', 'minecraft:any_of') and isinstance(o.get('terms'), list):
                    for i, t in enumerate(o['terms']):
                        if isinstance(t, dict) and is_entity_pred(t):
                            o['terms'][i] = wrap_pred(t)
                        nest(t)
                for v in o.values():
                    nest(v)
            elif isinstance(o, list):
                for v in o:
                    nest(v)
        nest(cond)
        fix_chance_scores(cond)
        fix_disp(cond)
        fix_dt_tags(cond)
    rew = d.get('rewards')
    if isinstance(rew, dict):
        if 'loot_table' in rew and 'loot_tables' not in rew:
            lt = rew.pop('loot_table')
            rew['loot_tables'] = lt if isinstance(lt, list) else [lt]
        if 'recipe_id' in rew and 'recipes' not in rew:
            r = rew.pop('recipe_id')
            rew['recipes'] = r if isinstance(r, list) else [r]
    fix_disp(d)


# ---------- mcfunction transforms ----------
import re as _re

FN_KEY_RE = _re.compile(r'(?<![A-Za-z0-9_])function:"([A-Za-z0-9_:./-]+)"')
def fix_fn_key(text):
    n = 0
    def rep(m):
        nonlocal n
        n += 1
        v = m.group(1)
        if not v.startswith('minecraft:') and ':' not in v:
            v = 'minecraft:' + v
        return 'type:"%s"' % v
    return FN_KEY_RE.sub(rep, text), n

FN_KEY_UQ_RE = _re.compile(r'(?<![A-Za-z0-9_])function:([A-Za-z0-9_:./-]+)')
def fix_fn_key_uq(text):
    def rep(m):
        v = m.group(1)
        if ':' not in v:
            v = 'minecraft:' + v
        return 'type:"%s"' % v
    return FN_KEY_UQ_RE.sub(rep, text), len(FN_KEY_UQ_RE.findall(text))

BS_RE = _re.compile(r'(block_state:)\{\s*Name:\s*"([^"]+)"\s*\}')
def fix_block_state_str(text):
    n = 0
    def rep(m):
        nonlocal n
        n += 1
        bid = m.group(2)
        if ':' not in bid:
            bid = 'minecraft:' + bid
        return m.group(1) + '"%s"' % bid
    return BS_RE.sub(rep, text), n

RC_RE = _re.compile(
    r'modifier:\[\{type:"minecraft:random_chance",chance:([0-9.]+)\}\]')
def fix_inline_rc(text):
    n = 0
    def rep(m):
        nonlocal n
        n += 1
        return 'condition:{type:"minecraft:random_chance",chance:%s}' % m.group(1)
    return RC_RE.sub(rep, text), n

zin = zipfile.ZipFile(SRC8)
IC_DT_TAGS = load_ic_dt_tags(zin)
DT_TAG_ALL = {'minecraft:' + t for t in DT_TAGS} | IC_DT_TAGS
buf = io.BytesIO()
with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        data = zin.read(item.filename)
        fn = item.filename
        if fn.endswith('.json') and fn.startswith('resourcepacks/'):
            try:
                d = json.loads(data)
            except Exception:
                zout.writestr(item, data)
                continue
            try:
                if '/advancement/' in fn:
                    fix_adv(d)
                    data = json.dumps(d, separators=(',', ':')).encode()
                elif '/predicate/' in fn:
                    if isinstance(d, list):
                        d = {'type': 'minecraft:all_of', 'terms': d}
                        stats['predwrap'] += 1
                    fix_chance_scores(d); fix_dt_tags(d)
                    data = json.dumps(d, separators=(',', ':')).encode()
                elif '/item_modifier/' in fn:
                    if isinstance(d, list):
                        d = {'type': 'minecraft:sequence', 'functions': d}
                        stats['modwrap'] += 1
                    fix_loot(d)
                    data = json.dumps(d, separators=(',', ':')).encode()
                elif '/loot_table/' in fn:
                    fix_loot(d)
                    data = json.dumps(d, separators=(',', ':')).encode()
                elif '/recipe/' in fn:
                    fix_disp(d)
                    if d != json.loads(zin.read(item.filename)):
                        data = json.dumps(d, separators=(',', ':')).encode()
                elif '/enchantment/' in fn:
                    orig = json.loads(data)
                    fix_dt_tags(d)
                    if d != orig:
                        data = json.dumps(d, separators=(',', ':')).encode()
                else:
                    orig = json.loads(data)
                    fix_dt_tags(d)
                    if d != orig:
                        data = json.dumps(d, separators=(',', ':')).encode()
            except Exception as e:
                print('PATCHFAIL', fn, e)
            zout.writestr(item, data)
        elif fn.endswith('.mcfunction') and fn.startswith('resourcepacks/'):
            try:
                t = data.decode('utf-8')
            except Exception:
                zout.writestr(item, data); continue
            t, n1 = fix_fn_key(t)
            t, n1u = fix_fn_key_uq(t)
            n1 += n1u
            t, n2 = fix_block_state_str(t)
            t, n3 = fix_inline_rc(t)
            stats['fnkey'] += n1; stats['bsstr'] += n2; stats['inlrc'] += n3
            zout.writestr(item, t.encode('utf-8'))
        else:
            zout.writestr(item, data)
with open(DST, 'wb') as f:
    f.write(buf.getvalue())
print('wrote', DST, 'stats:', dict(stats))
