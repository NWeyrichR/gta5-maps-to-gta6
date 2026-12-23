#!/bin/bash
# make_types.sh <out base> <folder with .zdr>: archetypes, at most 290 per file (the stock file they are made from has room for 295): <base>.ztyp, <base>_b.ztyp ...
# Tiles that have ladders are left out: make_ladders.py writes their types.
cd /d/SANDY || exit 1; base=$1; dir=$2; k=0; L=(_all _all_b _all_c _all_d _all_e _all_f _all_g _all_h)
rm -f "D:/SANDY/$base"_all.ztyp "D:/SANDY/$base"_all_[b-h].ztyp
ls $dir/*.zdr | grep -v -F -f <(sed "s/$/.zdr/;s/^/\//" out/ny/ladder_tiles.txt) | xargs -n 290 | while read -r part; do
  A=""; for f in $part; do A="$A $(basename $f .zdr):$f"; done
  python -I tools/make_ny_ztyp.py extract/ztyp_known/001009ad5000.sys ${base}${L[$k]}.ztyp $A | tail -1; k=$((k+1))
done
