"""loadouts.py: weapon kits for San Andreas' gangs, added to VI's own list (common:/data/ai/loadouts.meta). A kit draws one thing by chance for every person; chances are weights, the game divides them by their sum. Empty hands are a profile of their own (pop.py, _bare): an item whose condition is false is left out of the draw.
San Andreas gives its gangs 9 mm pistols, the Micro Uzi, the Tec-9 and the AK-47, and its script puts a bat or a knife into some hands. VI's nearest: SMG_MICRO, SMG_MACHINE (the Tec-9), AUTORIFLE_ASSAULT. A pistol or a knife stays hidden until it is needed; a bat is carried in the hand."""
import re,sys
SRC='D:/SADLC/work/life/common/hash_94e4c88dec8182dd';OUT='D:/SADLC/work/life/pop/new/sa_loadouts.meta'
R,P='WEAPONRECIPE_','WEAPONPRESET_'
KNIFE,BLADE,CUT,BAT,PIPE,KNUCKLE,CUE,CROW=(P+'MELEE_'+n for n in('KNIFE_SWITCHBLADE','KNIFE_FIXED','MACHETE_STANDARD','BAT_WOOD','PIPE_01A','KNUCKLE_STANDARD','POOLCUE_STANDARD','CROWBAR_01A'))
GUN,OLD,UZI,TEC,AK,PUMP=R+'PISTOL_CIVILIAN_AMBIENT_S4S_01',R+'PISTOL_CIVILIAN_AMBIENT_WORN_01',R+'SMG_MICRO_AMBIENT_S4S_01',R+'SMG_MACHINE_AMBIENT_S4S_01',P+'AUTORIFLE_ASSAULT_STANDARD',P+'SHOTGUN_PUMPACTION_STANDARD'
GLOCK=R+'PISTOL_POLYMER_AMBIENT_S4S_01'
HAND={BAT,PIPE,CUE,CROW,AK,PUMP}                                                                   # carried where one sees it
KITS={'BLACK':((GLOCK,.12),(OLD,.10),(UZI,.10),(TEC,.10),(KNIFE,.10),(BAT,.10),(KNUCKLE,.05),(PIPE,.03)),           # Grove Street, Ballas
      'LATIN':((GUN,.12),(OLD,.10),(UZI,.06),(TEC,.10),(KNIFE,.14),(BLADE,.06),(BAT,.08),(CROW,.04)),               # Aztecas, Vagos, Rifa
      'MOB':((GLOCK,.20),(GUN,.14),(UZI,.10),(AK,.05),(KNUCKLE,.08),(CUE,.05),(BAT,.05)),                            # the Mafia, the Russians
      'TRIAD':((GUN,.16),(UZI,.12),(TEC,.06),(AK,.04),(CUT,.14),(BLADE,.10),(PIPE,.03))}                            # Triads, Da Nang Boys
name=lambda k: 'LO_SA_GANG_'+k
def kit(k,q):
    assert sum(c for _,c in q)<=1
    o='    <Item>\n      <Name>%s</Name>\n      <Items>\n        <Item type="CLoadOutRandom">\n          <Items>\n'%name(k)
    for w,c in q:
        o+='            <Item>\n              <Item type="CLoadOutWeapon">\n                <%s>%s</%s>\n                <Flags>%sInfiniteAmmo</Flags>\n              </Item>\n              <Chance value="%f" />\n            </Item>\n'%(*(('WeaponRecipe' if w.startswith(R) else 'WeaponPreset'),w,('WeaponRecipe' if w.startswith(R) else 'WeaponPreset')),'EquipThisWeapon ' if w in HAND else '',c)
    return o+'          </Items>\n        </Item>\n      </Items>\n    </Item>\n'
def main():
    s=open(SRC,encoding='utf-8-sig',newline='').read().replace('\r\n','\n')
    for q in KITS.values():
        for w,_ in q: assert w in s,w
    i=s.index('  </LoadOuts>');s=s[:i]+''.join(kit(k,q) for k,q in KITS.items())+s[i:]
    import xml.etree.ElementTree as T;T.fromstring(s.encode());open(OUT,'w',encoding='utf-8',newline='\n').write(s);print('kits',{k:'%d%% with a gun, %d%% with something else'%(100*sum(c for w,c in q if 'MELEE' not in w)/sum(c for _,c in q),100*sum(c for w,c in q if 'MELEE' in w)/sum(c for _,c in q)) for k,q in KITS.items()})
if __name__=='__main__': main()
