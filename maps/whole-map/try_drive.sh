#!/bin/bash
# try_drive.sh x y z [photos]: starts the game anew at a place, then the drive test from there. Prints script errors and the longest standstills
cd /d/GTAV; V="/c/Users/nic/Desktop/vodka v0.4.13"
bash tools/cycle.sh $1 $2 $3 | tail -2; [ -d /d/SANDY/out/drive ] && mv /d/SANDY/out/drive /d/SANDY/out/old_drive_$(date +%s); mkdir -p /d/SANDY/out/drive
sed "s/local X, Y, Z, MODEL = 1384.0, -1119.0, 6.0/local X, Y, Z, MODEL = $1, $2, $3 + 1.0/; s/>= 18/>= ${4:-9}/g" tools/city_drive.luau > out/drive_s.luau; bash tools/city_drive.sh D:/GTAV/out/drive_s.luau
echo "== errors"; grep -a "ERROR" "$V/vise.log" | grep -v starter_demo | tail -5 | cut -c1-200; echo "== longest standstills (ms)"; grep -aoE "severe [0-9]+us top [a-z-]+" "$V/vise.log" | awk '{print int($2/1000), $4}' | sort -rn | head -5; echo "== traffic"; grep -a "vc2vi npcs: cars" "$V/vise.log" | tail -2 | cut -c1-200
