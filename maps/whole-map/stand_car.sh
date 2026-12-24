#!/bin/bash
# stand_car.sh x y z: starts the game anew, puts the player into a car that stands still, 6 pictures in a minute: does anything break the car? Prints the damages the plugin saw (needs vc2vi_debug.txt)
cd /d/GTAV; V="/c/Users/nic/Desktop/vodka v0.4.13"; : > "$V/plugins/vc2vi_map.log"
[ -n "$KEEP" ] || bash tools/cycle.sh $1 $2 $3 | tail -2; mv /d/SANDY/out/drive /d/SANDY/out/old_drive_$(date +%s); mkdir -p /d/SANDY/out/drive
sed "s/local X, Y, Z, MODEL = 1384.0, -1119.0, 6.0/local X, Y, Z, MODEL = $1, $2, $3 + 1.0/; s/>= 18/>= 6/g; /TASK_VEHICLE_DRIVE_WANDER/d" tools/city_drive.luau > out/stand_s.luau; bash tools/city_drive.sh D:/GTAV/out/stand_s.luau
echo "== plugin"; grep -aE "wear:|border" "$V/plugins/vc2vi_map.log" | sort | uniq -c | sort -rn | head -20
echo "== standstills (ms)"; grep -aoE "severe [0-9]+us top [a-z-]+" "$V/vise.log" | awk '{print int($2/1000), $4}' | sort -rn | head -5; grep -a "ERROR" "$V/vise.log" | grep -v starter_demo | tail -4 | cut -c1-200
