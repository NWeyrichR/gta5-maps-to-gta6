#!/bin/bash
# city_parts.sh: the parts of all exported areas (order in out/areas.txt) as extract/city<0-9a-z> (junctions), so that every builder reads them as one area: AREA=city
cd /d/GTAV || exit 1; k=0; N=(0 1 2 3 4 5 6 7 8 9 a b c d e f g h i j k l m n o p q r s t u v w x y z); for q in 0 1 2 3 4 5 6 7 8 9 a b c d e f g h i j k l m n o p q r s t u v w x y z; do N+=(_$q); done   # after 36 parts: city_0 ...
for a in $(cat out/areas.txt); do for d in extract/$a[0-9]; do [ -d "$d" ] || continue; c=extract/city${N[$k]}; k=$((k+1)); [ -e $c ] && { [ "$(readlink -f $c)" = "$(readlink -f $d)" ] || { echo "WRONG LINK $c"; exit 1; }; continue; }
  cmd //c mklink //J "$(cygpath -w $PWD/$c)" "$(cygpath -w $PWD/$d)" > /dev/null || exit 1; done; done; ls -d extract/city? extract/city_? 2>/dev/null | wc -l
