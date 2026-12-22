# hover.ps1 prefix x,y x,y ...: puts the cursor on points of the game window (0..1) in the pause map and takes a picture of each
param([string]$prefix, [Parameter(ValueFromRemainingArguments)][string[]]$pts)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class H { [DllImport("user32.dll")] public static extern bool SetProcessDPIAware(); [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r); [DllImport("user32.dll")] public static extern void mouse_event(uint f,int dx,int dy,uint d,UIntPtr e);
 public struct R { public int L,T,Rr,B; } }
"@
[void][H]::SetProcessDPIAware(); $g = Get-Process vodka | Select-Object -First 1; $r = New-Object H+R; [void][H]::GetWindowRect($g.MainWindowHandle, [ref]$r)
$w = $r.Rr - $r.L; $h = $r.B - $r.T; $i = 0; "window $w x $h"
foreach ($p in $pts) { $x,$y = $p -split ';'; [void][H]::SetCursorPos($r.L + [double]$x * $w, $r.T + [double]$y * $h); [H]::mouse_event(1,1,0,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 900
 $b = New-Object Drawing.Bitmap $w,$h; $c = [Drawing.Graphics]::FromImage($b); $c.CopyFromScreen($r.L,$r.T,0,0,$b.Size); $b.Save("$prefix$i.png"); $c.Dispose(); $b.Dispose(); $i++ }
