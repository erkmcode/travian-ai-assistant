$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$cases = Get-Content -Encoding UTF8 -Raw -LiteralPath (Join-Path $PSScriptRoot 'cases.json') | ConvertFrom-Json
foreach ($case in $cases) {
    $w = [int]$case.width
    $bitmap = [Drawing.Bitmap]::new($w, [int]($w*9/16))
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    $font = [Drawing.Font]::new('Segoe UI', [single]($w/42), [Drawing.GraphicsUnit]::Pixel)
    try {
        $graphics.Clear([Drawing.Color]::White)
        $y = 36
        foreach ($line in $case.lines) {
            $graphics.DrawString($line,$font,[Drawing.Brushes]::Black,48,$y)
            $y += [int]($w/17)
        }
        $format = if ($case.file.EndsWith('.jpg')) { [Drawing.Imaging.ImageFormat]::Jpeg } else { [Drawing.Imaging.ImageFormat]::Png }
        $bitmap.Save((Join-Path $PSScriptRoot $case.file),$format)
    } finally {
        $font.Dispose()
        $graphics.Dispose()
        $bitmap.Dispose()
    }
}
