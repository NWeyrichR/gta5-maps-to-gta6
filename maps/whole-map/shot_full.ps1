# shot_full.ps1 <png>: the game window in its real size, without loss
param($f); Add-Type -AssemblyName System.Drawing
Add-Type 'using System;using System.Runtime.InteropServices;public static class Q{[DllImport("user32.dll")]public static extern bool SetProcessDPIAware();[DllImport("user32.dll")]public static extern bool GetWindowRect(IntPtr h,out R r);[DllImport("user32.dll")]public static extern IntPtr GetForegroundWindow();public struct R{public int L,T,Rr,B;}}'
[void][Q]::SetProcessDPIAware(); $h=(Get-Process vodka).MainWindowHandle; if([Q]::GetForegroundWindow() -ne $h){'game not in front';exit 1}
$r=New-Object Q+R; [void][Q]::GetWindowRect($h,[ref]$r); $b=New-Object Drawing.Bitmap ($r.Rr-$r.L),($r.B-$r.T); [Drawing.Graphics]::FromImage($b).CopyFromScreen($r.L,$r.T,0,0,$b.Size); $b.Save($f,[Drawing.Imaging.ImageFormat]::Png); "$($b.Width)x$($b.Height) $f"
