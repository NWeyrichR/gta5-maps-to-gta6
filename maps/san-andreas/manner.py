"""manner.py: VI's list of personalities with one change: a player who is Jason gets the ways of a gang man (WAYS below) and not Jason's. San4San's walk was not liked by the user (2026-12-30). The archetype, which the player's controls need, stays.
Written to work/life/pop/new/sa_personality"""
import struct,sys
SRC='D:/SADLC/work/style/hash_de742cefb1a00b9a';OUT='D:/SADLC/work/life/pop/new/sa_personality';JASON=0x257E5BAC
# men of VI's gangs: plain, San4San, M7 and seven others; an argument chooses another one: manner.py M7
WAYS=dict(gang=0x9B8B72E0,san4san=0x60538B09,m7=0x9BB19236,g3=0x51D903F2,g4=0x395A9C9C,g5=0x8F433A9F,g6=0x55C98D38,g7=0xE49E0BB7,g8=0x95BA49B2,g9=0x3EA5418E,jason=JASON)
STREET=WAYS[(sys.argv[1:] or ['gang'])[0].lower()]
# The game keeps in memory only the style that the player's line in the list of people names (hero.py). Another one here than there = animations taken away while in use:
# the game fell within a minute (2026-12-30). So both files are always written together, from the same choice.
def main():
    b=bytearray(open(SRC,'rb').read());n=0
    for archetype in(0x072B3FF4,0x60BA14FF):
        k=struct.pack('<II',archetype,JASON);assert b.count(k)==1,(hex(archetype),b.count(k));i=b.index(k);b[i+4:i+8]=struct.pack('<I',STREET);n+=1
    open(OUT,'wb').write(b);print(n,'options changed')
    import hero;hero.main(style=STREET)
main()
