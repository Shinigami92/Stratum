# Moves the windows of automatic runs (editors and games with -unattended from this project) to the second monitor, without giving them the focus.
#   Tools/second_screen.ps1             once
#   Tools/second_screen.ps1 -Seconds 60 keeps looking for new windows that long
param([int]$Seconds = 0)
Add-Type -AssemblyName System.Windows.Forms
$screen = [System.Windows.Forms.Screen]::AllScreens | Where-Object { -not $_.Primary } | Select-Object -First 1
if (-not $screen) { 'no second monitor'; exit }
Add-Type @"
using System; using System.Collections.Generic; using System.Runtime.InteropServices;
public static class StratumWindows {
	delegate bool Each(IntPtr h, IntPtr l);
	[StructLayout(LayoutKind.Sequential)] public struct Box { public int L, T, R, B; }
	[DllImport("user32.dll")] static extern bool EnumWindows(Each e, IntPtr l);
	[DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint id);
	[DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
	[DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out Box r);
	[DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int w, int t, uint flags);
	public static List<string> Move(HashSet<uint> ids, int x0, int y0, int x1, int y1) {
		var moved = new List<string>();
		EnumWindows((h, l) => {
			uint id; GetWindowThreadProcessId(h, out id); Box r;
			if (ids.Contains(id) && IsWindowVisible(h) && GetWindowRect(h, out r) && r.R - r.L > 50 && (r.L < x0 || r.L >= x1)) {
				SetWindowPos(h, IntPtr.Zero, x0 + 40, y0 + 40, 0, 0, 0x0001 | 0x0004 | 0x0010);     // keeps size and order, no focus
				moved.Add(id + " from " + r.L + "," + r.T + " size " + (r.R - r.L) + "x" + (r.B - r.T));
			}
			return true;
		}, IntPtr.Zero);
		return moved;
	}
}
"@
$b = $screen.WorkingArea
$until = (Get-Date).AddSeconds($Seconds)
do {
	$ids = New-Object 'System.Collections.Generic.HashSet[uint32]'
	Get-CimInstance Win32_Process -Filter "Name LIKE 'UnrealEditor%'" | Where-Object { $_.CommandLine -match 'Stratum\.uproject' -and $_.CommandLine -match '-unattended' } | ForEach-Object { [void]$ids.Add([uint32]$_.ProcessId) }
	if ($ids.Count) { [StratumWindows]::Move($ids, $b.Left, $b.Top, $b.Right, $b.Bottom) }
	if ((Get-Date) -lt $until) { Start-Sleep -Milliseconds 400 }
} while ((Get-Date) -lt $until)
