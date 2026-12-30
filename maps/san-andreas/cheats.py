"""cheats.py: San Andreas' cheats. The game keeps no words, only a CRC-32 (no final xor) of the last 6 to 29 letters typed, read backwards; so several words can open the same cheat, as the published pairs do.
Reads the table out of the user's own gta-sa.exe and checks our list of words against it. -> work/cheats/cheats.json"""
import struct,zlib,json,glob,collections
G='E:/SteamLibrary/steamapps/common/Grand Theft Auto San Andreas/'
key=lambda w: zlib.crc32(w.upper()[::-1].encode())^0xFFFFFFFF
#        effect: words
LIST='''weapons1 LXGIWYL THUGSARMOURY
weapons2 KJKSZPJ PROFESSIONALSKIT
weapons3 UZUMYMW NUTTERSTOYS
health HESOYAM INEEDSOMEHELP
stars_up OSRBLHH TURNUPTHEHEAT
stars_clear ASNAEB TURNDOWNTHEHEAT
sunny AFZLLQLL PLEASANTLYWARM
hot ICIKPYH TOODAMNHOT
overcast ALNSFMZO DULLDULLDAY
rain AUIFRVQS STAYINANDWATCHTV
fog CFVFGMJ CANTSEEWHEREIMGOING
fast_clock YSOHNUL TIMEJUSTFLIESBY
fast PPGWJHT SPEEDITUP
slow LIYOAAY SLOWITDOWN
riot_fight AJLOJYQY ROUGHNEIGHBOURHOOD
bounty BAGOWPG STOPPICKINGONME
all_armed FOOOXFT SURROUNDEDBYNUTTERS
rhino AIWPRTON TIMETOKICKASS
bloodring CQZIJMB OLDSPEEDDEMON
rancher JQNTDMH DOUGHNUTHANDICAP
hotring1 PDNEJOH NOTFORPUBLICROADS
hotring2 VPJTQWV JUSTTRYANDSTOPME
romero AQTBCODX WHERESTHEFUNERAL
stretch KRIJEBR CELEBRITYSTATUS
trash UBHYZHQ TRUEGRIME
caddy RZHSUEW 18HOLES
boom CPKTNWT ALLCARSGOBOOM
wheels XICWMD WHEELSONLYPLEASE
handling PGGOMOY STICKLIKEGLUE
suicide SZCMAWO GOODBYECRUELWORLD
green ZEIIVG DONTTRYANDSTOPME
mad_drivers YLTEICZ ALLDRIVERSARECRIMINALS
pink LLQPFBN PINKISTHENEWCOOL
black IOWDLAC SOLONGASITSBLACK
boats_fly AFSNMSMW FLYINGFISH
fat BTCDBCB WHOATEALLTHEPIES
muscle JYSDSOD BUFFMEUP
skinny KVGYZQK LEANANDMEAN
elvis ASBHGRB BLUESUEDESHOES
peds_attack BGLUAWML ATTACKOFTHEVILLAGEPEOPLE
beach CIKGCGX LIFESABEACH
gangs_only MROEMZH ONLYHOMIESALLOWED
gangs_control BIFBUZZ BETTERSTAYINDOORS
ninja AFPHULTL NINJATOWN
love BEKKNQV LOVECONQUERSALL
poor_cars BGKGTJH EVERYONEISPOOR
rich_cars GUSNHDE EVERYONEISRICH
cars_fly RIPAZHA CHITTYCHITTYBANGBANG
bunny JHJOECW CJPHONEHOME
hydra JUMPJET
vortex KGGGDKP IWANTTOHOVER
smash JCNRUAD TOUCHMYCARYOUDIE
nitro COXEFGU SPEEDFREAK
bubble BSXSGGC BUBBLECARS
midnight XJVSNAJ NIGHTPROWLER
evening OFVIAC DONTBRINGONTHENIGHT
thunder MGHXYRM SCOTTISHSUMMER
sandstorm CWJXUOC SANDINMYEARS
jump LFGMHAL KANGAROO
invincible BAGUVIX NOONECANHURTME
oxygen CVWKXAM MANFROMATLANTIS
parachute AIYPWZQP LETSGOBASEJUMPING
jetpack YECGAA ROCKETMAN
never_wanted AEZAKMI IDOASIPLEASE
six_stars LJSPQK BRINGITON
punch IAVENJQ STINGLIKEABEE
hunger AEDUWNV IAMNEVERHUNGRY
riot IOJUFZN STATEOFEMERGENCY
funhouse PRIEBJ CRAZYTOWN
adrenaline MUNASEF TAKEACHILLPILL
ammo WANRLTW FULLCLIP
driveby OUIQDMW IWANNADRIVEBY
empty_streets THGLOJ GHOSTTOWN
country FVTMNBZ HICKSVILLE
recruit_pistol SJMAHPE WANNABEINMYGANG
recruit_ak BMTPWHR NOONECANSTOPUS
recruit_rocket ZSOXFSQ ROCKETMAYHEM
respect OGXSDAG WORSHIPME
appeal EHIBXQS HELLOLADIES
stamina VKYPQCF ICANGOALLNIGHT
hitman NCSGDAG PROFESSIONALKILLER
driver VQIMAHA NATURALTALENT
hunter OHDUDE
quad AKJJYGLC FOURWHEELFUN
tanker AMOMHRER HITTHEROADJACK
dozer EEGCYXT ITSALLBULL
stunt URKQSRK FLYINGTOSTUNT
monster AGBDLCID MONSTERMASH'''
# the codes of the controller, as published for the PlayStation 2 (S square, T triangle, C circle)
PADS='''health R1 R2 L1 X LEFT DOWN RIGHT UP LEFT DOWN RIGHT UP
invincible DOWN X RIGHT LEFT RIGHT R1 RIGHT DOWN UP T
weapons1 R1 R2 L1 R2 LEFT DOWN RIGHT UP LEFT DOWN RIGHT UP
weapons2 R1 R2 L1 R2 LEFT DOWN RIGHT UP LEFT DOWN DOWN LEFT
weapons3 R1 R2 L1 R2 LEFT DOWN RIGHT UP LEFT DOWN DOWN DOWN
ammo L1 R1 S R1 LEFT R2 R1 LEFT S DOWN L1 L1
stars_up R1 R1 C R2 LEFT RIGHT LEFT RIGHT LEFT RIGHT
stars_up R1 R1 C R2 RIGHT LEFT RIGHT LEFT RIGHT LEFT
stars_clear R1 R1 C R2 UP DOWN UP DOWN UP DOWN
six_stars C RIGHT C RIGHT LEFT S X DOWN
never_wanted C RIGHT C RIGHT LEFT S T UP
fat T UP UP LEFT RIGHT S C DOWN
muscle T UP UP LEFT RIGHT S C LEFT
skinny T UP UP LEFT RIGHT S C RIGHT
respect L1 R1 T DOWN R2 X L1 UP L2 L2 L1 L1
appeal C T T UP C R1 L2 UP T L1 L1 L1
driver S L2 X R1 L2 L2 LEFT R1 RIGHT L1 L1 L1
hitman DOWN S X LEFT R1 R2 LEFT DOWN DOWN L1 L1 L1
oxygen DOWN LEFT L1 DOWN DOWN R2 DOWN L2 DOWN
hunger S L2 R1 T UP S L2 UP X
suicide RIGHT L2 DOWN R1 LEFT LEFT R1 L1 L2 L1
jump UP UP T T UP UP LEFT RIGHT S R2 R2
jetpack LEFT RIGHT L1 L2 R1 R2 UP DOWN LEFT RIGHT
rhino C C L1 C C C L1 L2 R1 T C T
hunter C X L1 C C L1 C R1 R2 L2 L1 L1
tanker R1 UP LEFT RIGHT R2 UP RIGHT S RIGHT L2 L1 L1
dozer R2 L1 L1 RIGHT RIGHT UP UP X L1 LEFT
rancher UP RIGHT RIGHT L1 RIGHT UP S L2
bloodring DOWN R1 C L2 L2 X R1 L1 LEFT LEFT
hotring1 R1 C R2 RIGHT L1 L2 X X S R1
hotring2 R2 L1 C RIGHT L1 R1 RIGHT UP C R2
romero DOWN R2 DOWN R1 L2 LEFT R1 L1 LEFT RIGHT
stretch R2 UP L2 LEFT LEFT R1 L1 C RIGHT
trash C R1 C R1 LEFT LEFT R1 L1 C RIGHT
caddy C L1 UP R1 L2 X R1 L1 C X
parachute LEFT RIGHT L1 L2 R1 R2 R2 UP DOWN RIGHT L1
monster RIGHT UP R1 R1 R1 DOWN T T X C L1 L1
stunt C UP L1 L2 DOWN R1 L1 L1 LEFT LEFT X T
quad LEFT LEFT DOWN DOWN UP UP S C T R1 R2
smash L1 L2 L2 UP DOWN DOWN UP R1 R2 R2
boom R2 L2 R1 L1 L2 R2 S T C T L2 L1
handling T R1 R1 LEFT R1 L1 R2 L1
cars_fly S DOWN L2 UP L1 C UP X LEFT
boats_fly R2 C UP L1 RIGHT R1 RIGHT UP S T
bunny T S C C S C C L1 L2 L2 R1 R2
black C L2 UP R1 LEFT X R1 L1 LEFT C
pink C L1 DOWN L2 LEFT X R1 L1 RIGHT C
rich_cars UP L1 R1 UP RIGHT UP X L2 X L1
country T LEFT S R2 UP L2 DOWN L1 X L1 L1 L1
poor_cars L2 RIGHT L1 UP X L1 L2 R2 R1 L1 L1 L1
empty_streets X DOWN UP R2 DOWN T L1 T LEFT
green RIGHT R1 UP L2 L2 LEFT R1 L1 R1 R1
driveby UP UP S L2 RIGHT X R1 DOWN R2 C
nitro LEFT T R1 L1 UP S T DOWN C L2 L1 L1
bubble S R2 DOWN DOWN LEFT DOWN LEFT LEFT L2 X
riot L2 RIGHT L1 T RIGHT RIGHT R1 L1 RIGHT L1 L1 L1
riot_fight DOWN LEFT UP LEFT X R2 R1 L2 L1
bounty DOWN UP UP UP X R2 R1 L2 L2
all_armed X L1 UP S DOWN X L2 T DOWN R1 L1 L1
mad_drivers R2 C R1 L2 LEFT R1 L1 R2 L2
beach UP UP DOWN DOWN S C L1 R1 T DOWN
love RIGHT L2 L2 DOWN L2 UP UP L2 R2
elvis L1 C T L1 L1 S L2 UP DOWN LEFT
gangs_only L2 UP R1 R1 LEFT R1 R1 R2 RIGHT DOWN
gangs_control LEFT RIGHT RIGHT RIGHT LEFT X DOWN UP S RIGHT
recruit_pistol DOWN S UP R2 R2 UP RIGHT RIGHT UP
recruit_rocket R2 R2 R2 X L2 L1 R2 L1 DOWN X
slow T UP RIGHT DOWN S R2 R1
fast T UP RIGHT DOWN L2 L1 S
hot R2 X L1 L1 L2 L2 L2 DOWN
sunny R2 X L1 L1 L2 L2 L2 T
overcast R2 X L1 L1 L2 L2 L2 S
fog R2 X L1 L1 L2 L2 L2 X
rain R2 X L1 L1 L2 L2 L2 C
sandstorm UP DOWN L1 L1 L2 L2 L1 L2 R1 R2
evening LEFT LEFT L2 R1 RIGHT S S L1 L2 X
midnight S L1 R1 RIGHT X UP L1 LEFT LEFT
fast_clock C C L1 S L1 S S S L1 T C T'''
if __name__=='__main__':
    exe=max(glob.glob(G+'gta*sa*.exe'),key=lambda f:len(open(f,'rb').read()));b=open(exe,'rb').read();i=b.find(struct.pack('<I',key('HESOYAM')));print(exe,hex(i))
    a=i
    T=[struct.unpack_from('<I',b,i+4*k)[0] for k in range(-8,112)];at={k:n for n,k in enumerate(T)};O=[];same=0;bad=[]
    for l in LIST.split('\n'):
        e,*w=l.split();K={x:at.get(key(x)) for x in w};O.append((e,w,[hex(key(x)) for x in w],list(K.values())))
        if None in K.values(): bad.append((e,{x:(hex(key(x)),n) for x,n in K.items()}))
        same+=len(set(key(x) for x in w))==1 and len(w)>1
    print(len(O),'effects;',same,'pairs with one and the same key; not in the table:',len(bad));[print('  ',*q) for q in bad[:20]]
    used={n for o in O for n in o[3] if n is not None};print('order',[(o[0],o[3][0]) for o in O][:12],'keys without a word',[(n-8,hex(k)) for n,k in enumerate(T) if n not in used and 4<=n<105])
    json.dump(O,open('D:/SADLC/work/cheats/cheats.json','w'))
    # the plugin's table: effect, key of the letters; effect, buttons one byte each
    E_=[o[0] for o in O];B='UP DOWN LEFT RIGHT L1 R1 L2 R2 X C S T'.split();P=collections.OrderedDict()
    for l in PADS.split('\n'):
        e,*q=l.split();c=tuple(B.index(x) for x in q)
        if c in P: print('two effects for one code of the controller, left out:',e,P[c]);P[c]=None;continue
        P[c]=e
    P={c:e for c,e in P.items() if e};assert set(P.values())<=set(E_)
    with open('D:/VDLC/plugin/src/cheats_table.rs','w',newline='\n') as f:
        f.write('// made by tools/cheats.py\npub const KEYS: [(&str, u32); %d] = [\n'%len(O)+''.join('    ("%s", 0x%08x), // %s\n'%(o[0],key(o[1][0]),' '.join(o[1] if o[0]!='rancher' else o[1][:1])) for o in O)+'];\npub const PADS: [(&str, &[u8]); %d] = [\n'%len(P)+''.join('    ("%s", &%s),\n'%(e,list(c)) for c,e in P.items())+'];\n')
    print(len(P),'codes of the controller')
def models():
    """the rich and the poor codes: which of the street's models are kept away, by the trade the game gives them (cars.py)"""
    import cars
    RICH=('cars_sport','cars_sport-classic','cars_coupe','cars_classic','cars_convertible','cars_luxury')
    r=sorted(k for k,c in cars.OLD.items() if c in RICH);p=sorted(k for k,c in cars.OLD.items() if c not in RICH and c.startswith(('cars_','vans')));f=lambda l: ', '.join('0x%x'%k for k in l)
    open('D:/VDLC/plugin/src/cheats_cars.rs','w',newline='\n').write('// made by tools/cheats.py\npub const RICH: [u64; %d] = [%s];\npub const POOR: [u64; %d] = [%s];\n'%(len(r),f(r),len(p),f(p)));print(len(r),'rich',len(p),'poor')
if __name__=='__main__': models()
