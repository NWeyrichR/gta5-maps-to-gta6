"""moving.py <first line>: how many of our cars stand, from the traffic script's own lines in vise.log"""
import re,sys
L=open('C:/Users/nic/Desktop/vodka v0.4.13/vise.log',encoding='utf8',errors='ignore').read().split('\n')[int(sys.argv[1]):]
v=[int(x) for l in L if 'vc2vi npcs' in l for x in re.findall(r'\bcar -?\d+ -?\d+ [+-][\d.]+ v(\d+)',l)]
print(len(v),'seen, standing',sum(x==0 for x in v),'slow',sum(0<x<4 for x in v),'driving',sum(x>=4 for x in v),'mean %.1f m/s'%(sum(v)/max(1,len(v))))
