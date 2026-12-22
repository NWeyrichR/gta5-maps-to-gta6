# Drive GTA VI (VODKA) without a person: game.ps1 start|enter|shot <png>|stop|state
param([string]$cmd, [string]$arg)
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes,System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class W {
 [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
 [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
 [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern IntPtr FindWindowEx(IntPtr p, IntPtr a, string c, string t);
 [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
 [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
 [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
 public static IntPtr Find(uint pid, string t) { IntPtr h = IntPtr.Zero; while ((h = FindWindowEx(IntPtr.Zero, h, null, t)) != IntPtr.Zero) { uint q; GetWindowThreadProcessId(h, out q); if (q == pid) return h; } return IntPtr.Zero; }
 [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
 public struct R { public int L,T,Rr,B; }
}
"@
[void][W]::SetProcessDPIAware()
$V = "C:\Users\nic\Desktop\vodka v0.4.13"
function Get-Game { Get-Process vodka -ErrorAction SilentlyContinue | Select-Object -First 1 }
function Set-Front($h) { [W]::keybd_event(0x12,0,0,[UIntPtr]::Zero); [void][W]::SetForegroundWindow($h); [W]::keybd_event(0x12,0,2,[UIntPtr]::Zero); Start-Sleep -Milliseconds 400; [W]::GetForegroundWindow() -eq $h }
switch ($cmd) {
 'start' {
  if (Get-Game) { 'already running'; break }
  $l = Get-Process vodka-launcher -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $l) { Start-Process "$V\vodka-launcher.exe" -WorkingDirectory $V; Start-Sleep 8; $l = Get-Process vodka-launcher | Select-Object -First 1 }
  $h = [W]::Find($l.Id, 'VODKA')
  if ($h -eq [IntPtr]::Zero) { 'launcher window not found'; exit 1 }
  "launcher visible=$([W]::IsWindowVisible($h)) minimized=$([W]::IsIconic($h))"
  if (-not [W]::IsWindowVisible($h) -or [W]::IsIconic($h)) { [void][W]::ShowWindow($h, 9) }
  $root = [System.Windows.Automation.AutomationElement]::FromHandle($h)
  $c = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::NameProperty,'PLAY')
  # the launcher is a web view: its button tree only fills in after the first query
  $b = $null; for ($i = 0; $i -lt 20 -and -not $b; $i++) { $b = $root.FindFirst('Descendants',$c); if (-not $b) { Start-Sleep -Milliseconds 500 } }
  if (-not $b) { 'PLAY not found'; exit 1 }
  $b.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke(); 'started' }
 'enter' {
  $g = Get-Game; if (-not $g) { 'not running'; exit 1 }
  # only type when the game really has the focus, so keys never land in another window
  if (-not (Set-Front $g.MainWindowHandle)) { 'could not focus the game; no key sent'; exit 1 }
  [W]::keybd_event(0x0D,0x1C,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 120; [W]::keybd_event(0x0D,0x1C,2,[UIntPtr]::Zero); 'enter sent' }
 'f9' {
  $g = Get-Game; if (-not $g) { 'not running'; exit 1 }
  if (-not (Set-Front $g.MainWindowHandle)) { 'could not focus the game; no key sent'; exit 1 }
  [W]::keybd_event(0x78,0x43,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 120; [W]::keybd_event(0x78,0x43,2,[UIntPtr]::Zero); 'f9 sent' }
 'turn' {
  $g = Get-Game; if (-not $g) { 'not running'; exit 1 }
  if (-not (Set-Front $g.MainWindowHandle)) { 'could not focus the game; mouse not moved'; exit 1 }
  $x,$y = $arg -split ','; for ($i = 0; $i -lt 20; $i++) { [W]::mouse_event(1, [int]$x/20, [int]$y/20, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 12 }; 'turned' }
 'hold' {
  $g = Get-Game; if (-not $g) { 'not running'; exit 1 }
  if (-not (Set-Front $g.MainWindowHandle)) { 'could not focus the game; no key sent'; exit 1 }
  $vk,$sc,$ms = $arg -split ','; [W]::keybd_event([byte]$vk,[byte]$sc,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds ([int]$ms); [W]::keybd_event([byte]$vk,[byte]$sc,2,[UIntPtr]::Zero); "held $vk" }
 'key' {
  $g = Get-Game; if (-not $g) { 'not running'; exit 1 }
  if (-not (Set-Front $g.MainWindowHandle)) { 'could not focus the game; no key sent'; exit 1 }
  $vk,$sc = $arg -split ','; [W]::keybd_event([byte]$vk,[byte]$sc,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 120; [W]::keybd_event([byte]$vk,[byte]$sc,2,[UIntPtr]::Zero); "key $vk sent" }
 'steal' {  # F at a car door, then R quickly for 6 s: the driver fights back
  $g = Get-Game; if (-not $g) { 'not running'; exit 1 }
  if (-not (Set-Front $g.MainWindowHandle)) { 'could not focus the game; no key sent'; exit 1 }
  [W]::keybd_event(70,33,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 120; [W]::keybd_event(70,33,2,[UIntPtr]::Zero); Start-Sleep -Milliseconds 300
  for ($i = 0; $i -lt 55; $i++) { [W]::keybd_event(82,19,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 55; [W]::keybd_event(82,19,2,[UIntPtr]::Zero); Start-Sleep -Milliseconds 50 }; 'steal sent' }
 'wheel' {  # notches, negative = towards you
  $g = Get-Game; if (-not $g) { 'not running'; exit 1 }
  if (-not (Set-Front $g.MainWindowHandle)) { 'could not focus the game'; exit 1 }
  $n = [int]($arg -replace 'n','-'); for ($i = 0; $i -lt [math]::Abs($n); $i++) { [W]::mouse_event(0x800, 0, 0, [BitConverter]::ToUInt32([BitConverter]::GetBytes([int](120*[math]::Sign($n))),0), [UIntPtr]::Zero); Start-Sleep -Milliseconds 60 }; "wheel $n" }
 'shot' {
  $g = Get-Game; if (-not $g) { 'not running'; exit 1 }
  if (-not (Set-Front $g.MainWindowHandle)) { 'game not in front; no capture'; exit 1 }
  $r = New-Object W+R; [void][W]::GetWindowRect($g.MainWindowHandle,[ref]$r)
  $bmp = New-Object Drawing.Bitmap ($r.Rr-$r.L),($r.B-$r.T); $gr=[Drawing.Graphics]::FromImage($bmp)
  $gr.CopyFromScreen($r.L,$r.T,0,0,$bmp.Size)
  $s = New-Object Drawing.Bitmap $bmp,1280,([int](1280*$bmp.Height/$bmp.Width)); $ErrorActionPreference="Stop"; $s.Save($arg,[Drawing.Imaging.ImageFormat]::Jpeg); "saved $arg" }
 'pan' {  # "count,dx,prefix": a picture, a turn, a picture ... in one process (about 0.6 s each)
  $g = Get-Game; if (-not $g) { 'not running'; exit 1 }
  if (-not (Set-Front $g.MainWindowHandle)) { 'game not in front; no capture'; exit 1 }
  $n,$dx,$pre = $arg -split ','; $r = New-Object W+R; [void][W]::GetWindowRect($g.MainWindowHandle,[ref]$r)
  for ($k = 0; $k -lt [int]$n; $k++) {
    if ([W]::GetForegroundWindow() -ne $g.MainWindowHandle) { 'lost focus; stopped'; exit 1 }
    $bmp = New-Object Drawing.Bitmap ($r.Rr-$r.L),($r.B-$r.T); $gr=[Drawing.Graphics]::FromImage($bmp); $gr.CopyFromScreen($r.L,$r.T,0,0,$bmp.Size)
    $bmp.Save("$pre$k.jpg",[Drawing.Imaging.ImageFormat]::Jpeg); $gr.Dispose(); $bmp.Dispose()
    for ($i = 0; $i -lt 20; $i++) { [W]::mouse_event(1, [int]$dx/20, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 10 }
    Start-Sleep -Milliseconds 350 }
  "pan $n" }
 'stop' { $g = Get-Game; if ($g) { [void]$g.CloseMainWindow(); if (-not $g.WaitForExit(15000)) { $g.Kill() }; 'closed' } else { 'not running' } }
 'state' { $g = Get-Game; if ($g) { "running title='$($g.MainWindowTitle)' responding=$($g.Responding) ram=$([int]($g.WorkingSet64/1MB))MB" } else { 'not running' } }
}
