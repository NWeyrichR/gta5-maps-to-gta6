#!/bin/bash
# one_prop.sh name x: hot-load the one-prop test into the running game
V="/c/Users/nic/Desktop/vodka v0.4.13"; sed "s/@NAME/$1/;s/@X/$2/" /d/SANDY/tools/luau/tests/one_prop.luau > "$V/scripts/zz_one_$1.luau"
