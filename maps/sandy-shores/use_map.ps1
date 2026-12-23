# use_map.ps1 sandy|yankton : chooses the map the game loads (game closed). Sandy Shores is read from the hard disk through a junction.
param([Parameter(Mandatory)][ValidateSet('sandy','yankton')][string]$Map)
$ErrorActionPreference = 'Stop'
$V = 'C:\Users\nic\Desktop\vodka v0.4.13'; $S = "$V\mods\stream"; $keep = "$V\_stream_yankton"
if (Get-Process vodka -ErrorAction SilentlyContinue) { throw 'Close the game first.' }
$link = (Test-Path -LiteralPath $S) -and ((Get-Item -LiteralPath $S).LinkType -eq 'Junction')
$from = @{ sandy = 'D:\SANDY\out\phase1'; yankton = 'D:\VC2VI\out\phase1' }[$Map]
$maptile = @{ sandy = 'D:\SANDY\out\maptile\vc2vi_map.txt'; yankton = 'D:\VC2VI\out\maptile\vc2vi_map.txt' }[$Map]
foreach ($f in "$from\vc2vi_npcs.luau", "$from\vc2vi_places.luau", "$from\vc2vi_labels.txt", $maptile) { if (-not (Test-Path -LiteralPath $f)) { throw "missing $f" } }
if ($Map -eq 'sandy' -and -not $link) {
    if (Test-Path -LiteralPath $keep) { throw "$keep already exists" }
    if (-not (Test-Path 'D:\SANDY\stream\vc2vi_ss')) { throw 'Sandy Shores is not built' }
    Rename-Item -LiteralPath $S -NewName '_x_stream'; Move-Item -LiteralPath "$V\mods\_x_stream" -Destination $keep
    New-Item -ItemType Junction -Path $S -Target 'D:\SANDY\stream' | Out-Null
}
if ($Map -eq 'yankton' -and $link) {
    if (-not (Test-Path -LiteralPath "$keep\vc2vi")) { throw "$keep is not there" }
    [IO.Directory]::Delete($S)   # only the link; the files on D: stay
    Move-Item -LiteralPath $keep -Destination $S
}
$old, $new = @{ sandy = 'vc2vi_probe.luau', 'vc2vi_sandy.luau'; yankton = 'vc2vi_sandy.luau', 'vc2vi_probe.luau' }[$Map]
if (Test-Path -LiteralPath "$V\scripts\$old") { Remove-Item -LiteralPath "$V\scripts\$old" }
Copy-Item "$from\$new", "$from\vc2vi_npcs.luau", "$from\vc2vi_places.luau" "$V\scripts\" -Force
if (Test-Path -LiteralPath "$V\scripts\vc2vi_challenges.luau") { Remove-Item -LiteralPath "$V\scripts\vc2vi_challenges.luau" }
if (Test-Path -LiteralPath "$from\vc2vi_challenges.luau") { Copy-Item "$from\vc2vi_challenges.luau" "$V\scripts\" -Force }
if (Test-Path -LiteralPath "$V\scripts\vc2vi_police.luau") { Remove-Item -LiteralPath "$V\scripts\vc2vi_police.luau" }
if (Test-Path -LiteralPath "$from\vc2vi_police.luau") { Copy-Item "$from\vc2vi_police.luau" "$V\scripts\" -Force }
foreach ($n in "vc2vi_death.luau", "vc2vi_animals.luau") {
    if (Test-Path -LiteralPath "$V\scripts\$n") { Remove-Item -LiteralPath "$V\scripts\$n" }
    if (Test-Path -LiteralPath "$from\$n") { Copy-Item "$from\$n" "$V\scripts\" -Force }
}
Get-ChildItem -LiteralPath "$V\scripts\lib" -Filter vc2vi_*.luau | Remove-Item
if (Test-Path -LiteralPath "$from\lib") { Copy-Item "$from\lib\vc2vi_*.luau" "$V\scripts\lib\" }
Copy-Item "$from\vc2vi_labels.txt", $maptile "$V\plugins\" -Force
"map: $Map, $((Get-ChildItem -Recurse -File -LiteralPath $S).Count) files"
