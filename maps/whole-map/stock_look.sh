#!/bin/bash
# stock_look.sh x y z: starts the game with Leonida and without our map (level list and scripts put aside), holds the player at a place, keeps the logs in out/stock_*.log; closes the game and puts everything back at the end
V="/c/Users/nic/Desktop/vodka v0.4.13"; K=/d/GTAV/out/stock_kept; mkdir -p $K
# The scripts go back only after the game is closed: VISE loads them at once and our map would mix with the stock city.
back() { pwsh -NoProfile -File /d/SANDY/tools/game.ps1 stop | tail -1; sleep 6; for f in $K/*.luau; do [ -e "$f" ] && mv "$f" "$V/scripts/"; done; [ -e $K/vc2vi_level.txt ] && mv $K/vc2vi_level.txt "$V/plugins/"; rm -f "$V/scripts/zz_hold.luau"; }
trap back EXIT
pwsh -NoProfile -File /d/SANDY/tools/game.ps1 stop | tail -1; sleep 6; tasklist | grep -qi "^vodka.exe" && { echo STILL RUNNING; exit 1; }
mv "$V/scripts/vc2vi_beach.luau" "$V/scripts/vc2vi_npcs.luau" $K/; mv "$V/plugins/vc2vi_level.txt" $K/
cat > "$V/scripts/zz_hold.luau" <<L
local n = 0
vise.on_tick(function() n += 1 if n % 60 == 0 and n > 600 then local p = vise.native.call("PLAYER::PLAYER_PED_ID", "->h") vise.native.call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", p, true) vise.native.call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", p, $1, $2, $3, false, false, false, 0.0) if n % 600 == 0 then vise.log("hold: " .. n) end end end)
L
(bash /d/SANDY/tools/run_caught.sh 900 > /d/GTAV/out/cycle_game.txt 2>&1 &)
sleep 50; for k in $(seq 1 100); do grep -aq "hold: [0-9]*[3-9][0-9][0-9][0-9]" "$V/vise.log" && break; sleep 3; done; sleep 25
for f in items materials wishes records; do cp "$V/plugins/vc2vi_$f.log" /d/GTAV/out/stock_$f.log; done; pwsh -NoProfile -File /d/SANDY/tools/game.ps1 shot D:/SANDY/out/look/stock.png | tail -1
python - <<'P'
import sys,struct,collections;sys.path.insert(0,'D:/GTAV/tools');import visible as v
G,B=v.G,v.B;raw=G.rd(v.A,0x20*6000);C=collections.Counter();D=collections.Counter()
print('kinds mask',hex(G.u('I',B+0x7129300)[0]),'settings',G.rd(B+0x71292f8,8).hex())
for i in range(6000):
    e,f,mm,w,k=struct.unpack_from('<QfIQQ',raw,32*i)
    if not 0x10000<e<1<<47: continue
    try: x=G.rd(e,0xC0);t=G.u('I',struct.unpack_from('<Q',x,0x20)[0]+0x50)[0]
    except Exception: continue
    C[(k>>33&15,k>>43&1,mm>>18)]+=1
    if t&0x80 or k>>33&15==1: D[(k>>33&15,k>>43&1,hex(t),x[0x30:0x34].hex(),hex(struct.unpack_from('<Q',x)[0]-B))]+=1
print('kind, bit 43, sort'); [print(' ',a,n) for a,n in C.most_common(25)]
print('static types: kind, bit 43, flags, entity +30, class'); [print(' ',a,n) for a,n in D.most_common(20)]
P
