# idle.ps1: seconds since the last key or mouse movement and the window in front; look before closing the game
Add-Type @'
using System;using System.Text;using System.Runtime.InteropServices;
public class Idle {
  [StructLayout(LayoutKind.Sequential)] public struct L { public uint s; public uint t; }
  [DllImport("user32.dll")] public static extern bool GetLastInputInfo(ref L l);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
  public static uint Seconds() { L l = new L(); l.s = 8; GetLastInputInfo(ref l); return ((uint)Environment.TickCount - l.t) / 1000; }
  public static uint Front() { uint p; GetWindowThreadProcessId(GetForegroundWindow(), out p); return p; }
}
'@
$n = [Idle]::Seconds()
$n = if ($n -gt 2000000) { 'unknown (the last input carries a time in the future)' } else { "$n s" }
"idle $n, in front: $((Get-Process -Id ([Idle]::Front()) -ErrorAction SilentlyContinue).ProcessName)"
