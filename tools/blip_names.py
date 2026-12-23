"""blip_names.py folder_of_vise_lib: names for the hashes of the game's map icons (sprites) and icon styles, by trying likely words"""
import re, sys, itertools
lib = sys.argv[1]; H = lambda f: {int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{8})', open(f'{lib}/{f}', encoding='utf-8').read())}
SP, ST = H('game_ui_sprites.luau'), H('game_ui_styles.luau'); M = 0xffffffff
def step(h, t):
    for c in t.encode(): h = (h + c) & M; h = (h + (h << 10)) & M; h ^= h >> 6
    return h
def end(h): h = (h + (h << 3)) & M; h ^= h >> 11; return (h + (h << 15)) & M
W = """hospital police sheriff station gun ammo ammunation weapon weapons barber hair salon tattoo tattoos store shop shops clothes clothing market supermarket pharmacy gas fuel petrol airport airfield plane
helicopter heli boat dock marina garage mod mods car cars vehicle vehicles bike truck bank atm money cash fire medical clinic doctor hotel motel lodge safehouse home house property business race races racing
street offroad flag star bar bars club nightclub strip stripclub liquor food diner restaurant drink coffee fishing hunting hunt fish golf tennis gym basketball bowling pool darts arm wrestling cinema movie theater
theatre casino pawn pawnshop fence dealer drug drugs weed heist robbery score mission missions activity activities side stranger strangers random event events contact player friend enemy cop cops wanted waypoint
objective destination target pickup dropoff delivery package collectible collectibles photo camera safe jason lucia real estate dimez brian cal boobie raul character characters public transit bus train metro
taxi subway tow impound rental beach park zoo farm ranch prison jail court church school museum stadium mall general convenience hardware pets pet dog animal wildlife gator diving dive scuba surf jetski kayak
skydive parachute base jump stunt shooting range laundromat laundry carwash wash spray paint body chop chopshop junkyard scrapyard storage locker stash wardrobe bed sleep save phone computer laptop work job
jobs employment generic default small large area region zone radius north compass location locations point interest poi landmark information info question mark exclamation debug pink green red blue yellow white
black active inactive locked unlocked closed open new owned sale for_sale available completed complete hidden discovered undiscovered on off a b c d e 1 2 3 01 02 03 of the and in icon map radar blip style ped
cop_ped npc ally neutral gang rival crew group team ambient law crime witness security guard sniper bounty hunter leader boss key door entrance exit stairs elevator ladder up down left right""".split()
W = list(dict.fromkeys(W)); n = 0
for pre, T, what in [(p, SP, 'sprite') for p in ('', 'blip_', 'radar_', 'map_', 'icon_', 'blip_icon_', 'mp_', 'blip_sprite_', 'poi_', 'ui_blip_')] + [(p, ST, 'style') for p in ('blip_style_', 'blip_', '', 'blip_style_poi_', 'blip_style_mission_', 'blip_style_activity_', 'blip_style_shop_')]:
    h0 = step(0, pre); one = [(w, step(h0, w)) for w in W]
    for w, h in one:
        if end(h) in T: print(what, f'{end(h):08x}', pre + w); n += 1
        h = step(h, '_')
        for v in W:
            k = step(h, v)
            if end(k) in T: print(what, f'{end(k):08x}', pre + w + '_' + v); n += 1
print(n, 'names;', len(SP), 'sprites', len(ST), 'styles')
