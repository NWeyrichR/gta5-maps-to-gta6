#!/bin/bash
# make_props.sh: types of the fragments in out/zft -> out/ny/vc2vi_sp_all*.ztyp
cd /d/SANDY || exit 1; k=0; L=(_all _all_b _all_c _all_d _all_e _all_f _all_g _all_h)
ls out/zft/*.zft | xargs -n 290 | while read -r part; do A=""; for f in $part; do A="$A $(basename $f .zft):$f"; done
 python -I tools/make_ny_ztyp.py extract/ztyp_known/001009ad5000.sys out/ny/vc2vi_sp${L[$k]}.ztyp $A | tail -2; k=$((k+1)); done
