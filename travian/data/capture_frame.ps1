Add-Type -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;

public static class NativeCapture {
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out Rectangle rect);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out int pid);
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
    [DllImport("user32.dll")] public static extern IntPtr SetThreadDpiAwarenessContext(IntPtr mode);

    public static readonly Color Unpainted = Color.FromArgb(250, 1, 253);

    public static bool HasContent(Bitmap bitmap, bool window) {
        int width = bitmap.Width, height = bitmap.Height;
        int stepX = Math.Max(1, width / 256), stepY = Math.Max(1, height / 256);
        int columns = (width - 1) / stepX + 1, rows = (height - 1) / stepY + 1;
        bool[] blackColumns = new bool[columns];
        for (int i = 0; i < columns; i++) blackColumns[i] = true;
        bool[] blackRows = new bool[rows];
        int[] unpaintedColumns = new int[columns];
        byte[] pixels = new byte[width * 4];
        int firstR = -1, firstG = 0, firstB = 0;
        bool varied = false;
        BitmapData data = bitmap.LockBits(new Rectangle(0, 0, width, height),
                                        ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
        try {
            for (int y = 0, row = 0; y < height; y += stepY, row++) {
                Marshal.Copy(IntPtr.Add(data.Scan0, y * data.Stride), pixels, 0, pixels.Length);
                bool blackRow = true;
                int unpaintedRow = 0;
                for (int x = 0, column = 0; x < width; x += stepX, column++) {
                    int i = x * 4;
                    int b = pixels[i], g = pixels[i + 1], r = pixels[i + 2], a = pixels[i + 3];
                    if (a != 0) {
                        if (firstR < 0) { firstR = r; firstG = g; firstB = b; }
                        varied |= Math.Abs(r - firstR) >= 8 || Math.Abs(g - firstG) >= 8 ||
                                  Math.Abs(b - firstB) >= 8;
                    }
                    if (!window) continue;
                    bool black = a == 0 || (r <= 3 && g <= 3 && b <= 3);
                    blackRow &= black;
                    blackColumns[column] &= black;
                    bool unpainted = r == Unpainted.R && g == Unpainted.G && b == Unpainted.B;
                    unpaintedRow = unpainted ? unpaintedRow + 1 : 0;
                    unpaintedColumns[column] = unpainted ? unpaintedColumns[column] + 1 : 0;
                    if (unpaintedRow >= 3 || unpaintedColumns[column] >= 3) return false;
                }
                blackRows[row] = blackRow;
            }
        } finally {
            bitmap.UnlockBits(data);
        }
        return varied && (!window || (!HasBlackEdge(blackRows) && !HasBlackEdge(blackColumns)));
    }

    // Tam genişlikte veya yükseklikte siyah kenar bantları kısmi yakalamaya işaret eder.
    private static bool HasBlackEdge(bool[] samples) {
        int limit = Math.Max(3, (samples.Length + 7) / 8);
        int start = 0, end = samples.Length - 1;
        while (start < limit && samples[start]) start++;
        while (samples.Length - 1 - end < limit && samples[end]) end--;
        return start == limit || samples.Length - 1 - end == limit;
    }
}
"@ -ReferencedAssemblies System.Drawing

function Get-WindowFrameSize([IntPtr]$Handle, [int]$OwnerId) {
    $rect = [Drawing.Rectangle]::Empty
    $owner = 0
    $null = [NativeCapture]::GetWindowThreadProcessId($Handle, [ref]$owner)
    if ($owner -ne $OwnerId -or $owner -eq 0 -or [NativeCapture]::IsIconic($Handle) -or
        ![NativeCapture]::IsWindowVisible($Handle) -or
        ![NativeCapture]::GetClientRect($Handle, [ref]$rect) -or $rect.Width -lt 10 -or $rect.Height -lt 10) {
        return
    }
    $rect.Size
}

function Copy-WindowFrame([IntPtr]$Handle, [Drawing.Bitmap]$Bitmap, [uint32]$Flags) {
    $g = [Drawing.Graphics]::FromImage($Bitmap)
    try {
        $g.Clear([NativeCapture]::Unpainted)
        $dc = $g.GetHdc()
        try { [NativeCapture]::PrintWindow($Handle, $dc, $Flags) }
        finally { $g.ReleaseHdc($dc) }
    } finally {
        $g.Dispose()
    }
}

function Get-WindowFrame([IntPtr]$Handle, [int]$OwnerId, [int]$MaxDimension) {
    $size = Get-WindowFrameSize $Handle $OwnerId
    if (!$size) { return @{error='window'} }
    if ([Math]::Max($size.Width, $size.Height) -gt $MaxDimension) { return @{error='size'} }
    # İki mod da aynı pencerenin istemci alanını hedefler.
    foreach ($flags in @(3, 1)) {
        if ((Get-WindowFrameSize $Handle $OwnerId) -ne $size) { return @{error='window'} }
        $bitmap = [Drawing.Bitmap]::new($size.Width, $size.Height, [Drawing.Imaging.PixelFormat]::Format24bppRgb)
        $keep = $false
        try {
            $drawn = Copy-WindowFrame $Handle $bitmap $flags
            if ((Get-WindowFrameSize $Handle $OwnerId) -ne $size) { return @{error='window'} }
            if ($drawn -and [NativeCapture]::HasContent($bitmap, $true)) {
                $keep = $true
                return @{bitmap=$bitmap}
            }
        } finally {
            if (!$keep) { $bitmap.Dispose() }
        }
    }
    @{error='capture'}
}
