import sys
b=int(sys.argv[1]); L=[l.split() for l in open("D:/VC2VI/out/p30.txt")]; only=int(sys.argv[3])
rows=''.join(f'{{"{n}",{x},{y},{z},{"true" if b<0 or i+1==only else "false"}}},\n' for i,(n,x,y,z) in enumerate(L) if b>=0 or 'farl' not in n)
open(sys.argv[2],'w').write('''local O={'''+rows+'''}
local t=0
vise.on_tick(function() t+=1 if t%4~=1 or t>60 then return end
for i=1+(t//4)*20,math.min(#O,20+(t//4)*20) do local o=O[i] local _,h=pcall(vise.native.call,"OBJECT::GET_CLOSEST_OBJECT_OF_TYPE","v3,f32,u64,u64,b->h",o[2],o[3],o[4],50.0,vise.mm3_64(o[1]),0,false)
pcall(vise.native.call,"ENTITY::SET_ENTITY_VISIBLE","h,b->",h,o[5]) end end)
''')
