param([long]$HandleId, [int]$OwnerId, [int]$TestWidth, [switch]$Layout, [int]$UnitGap=50, [string]$ImagePath, [string]$Previous, [switch]$Synthetic, [switch]$Incremental)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$ocrWatch = [Diagnostics.Stopwatch]::new()
$prior = $null
if ($Incremental) { $prior = [Console]::In.ReadToEnd() | ConvertFrom-Json }
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Globalization.Language, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Foundation, ContentType=WindowsRuntime]
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new('tr'))
if (!$engine) { Write-Output '{"error":"language"}'; exit }
$max = [Windows.Media.Ocr.OcrEngine]::MaxImageDimension
if ($ImagePath -or $TestWidth -le 0) { . (Join-Path $PSScriptRoot 'capture_frame.ps1') }
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    } | Select-Object -First 1
function Resolve-Operation($operation, $resultType) {
    $task = $asTask.MakeGenericMethod($resultType).Invoke($null,@($operation))
    return $task.GetAwaiter().GetResult()
}
if ($ImagePath) {
    try { $bitmap = [Drawing.Bitmap]::new($ImagePath) }
    catch { Write-Output '{"error":"image"}'; exit }
} elseif ($TestWidth -gt 0) {
    $height = [int]($TestWidth * 9 / 16)
    if ($Layout) { $height = 1392 }
    $bitmap = [Drawing.Bitmap]::new($TestWidth,$height)
    $g = [Drawing.Graphics]::FromImage($bitmap)
    $g.Clear([Drawing.Color]::White)
    $font = [Drawing.Font]::new('Segoe UI', [single]($TestWidth / 60), [Drawing.GraphicsUnit]::Pixel)
    if ($Layout) {
        $font.Dispose()
        $font = [Drawing.Font]::new('Segoe UI', 26, [Drawing.GraphicsUnit]::Pixel)
        $ink = [Drawing.Brushes]::Black
        $g.DrawString('Saatlik üretim',$font,$ink,1600,350)
        for ($i=0; $i -lt 4; $i++) {
            $y = 410 + 46*$i
            $g.DrawString(@('Odun','Tuğla','Demir','Tahıl')[$i],$font,$ink,1600,$y)
            $g.DrawString(@('1410','1410','1410','1320')[$i],$font,$ink,1820,$y)
            $g.DrawString(@('1','3','8','1')[$i],$font,$ink,1600,($y+300))
            $g.DrawString(@('Kahraman','Phalanx','Kâşif','Heduan')[$i],$font,$ink,(1600+$UnitGap),($y+300))
        }
    } else {
    $y = 25
    if ($Synthetic) {
        $g.DrawString('Resource fields',$font,[Drawing.Brushes]::Black,40,$y)
        $y += [int]($TestWidth / 21)
    }
    foreach ($line in @('Odun 1250','Tuğla 2468','Demir 3500','Tahıl 4750','Kültür puanı 425','Göçmen 2','Köşk seviye 9','Saatlik odun 620')) {
        $g.DrawString($line,$font,[Drawing.Brushes]::Black,40,$y)
        $y += [int]($TestWidth / 21)
    }
    }
    $font.Dispose()
    $g.Dispose()
} else {
    $null = [NativeCapture]::SetThreadDpiAwarenessContext([IntPtr](-4))
    $capture = Get-WindowFrame ([IntPtr]$HandleId) $OwnerId $max
    if ($capture.error) { $capture | ConvertTo-Json -Compress; exit }
    $bitmap = $capture.bitmap
}
$size = [Math]::Max($bitmap.Width,$bitmap.Height)
if ($size -gt $max -and (!$ImagePath -or $size -gt 2*$max)) { $bitmap.Dispose(); Write-Output '{"error":"size"}'; exit }
if ($ImagePath) {
    try { $readable = [NativeCapture]::HasContent($bitmap, $false) }
    catch { $readable = $false }
    if (!$readable) {
        $bitmap.Dispose()
        Write-Output '{"error":"image"}'; exit
    }
}
$preview = [IO.MemoryStream]::new()
$bitmap.Save($preview,[Drawing.Imaging.ImageFormat]::Png)
$sha = [Security.Cryptography.SHA256]::Create()
$preview.Position = 0
$digest = [BitConverter]::ToString($sha.ComputeHash($preview)).Replace('-','')
$sha.Dispose()
if ($digest -eq $Previous) {
    $preview.Dispose()
    $bitmap.Dispose()
    Write-Output '{"duplicate":true}'; exit
}
$stream = [Windows.Storage.Streams.InMemoryRandomAccessStream]::new()
$outStream = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForWrite($stream)
$ratio = 1
if ($ImagePath -and ($bitmap.Width -ge 3600 -or $size -gt $max)) {
    $ratio = 2
    $small = [Drawing.Bitmap]::new($bitmap,[int]($bitmap.Width/2),[int]($bitmap.Height/2))
    $small.Save($outStream,[Drawing.Imaging.ImageFormat]::Png)
    $small.Dispose()
} else {
    $preview.WriteTo($outStream)
}
$outStream.Flush()
$stream.Seek(0)
$decoder = Resolve-Operation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$software = Resolve-Operation ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$ocrWatch.Start()
$result = Resolve-Operation ($engine.RecognizeAsync($software)) ([Windows.Media.Ocr.OcrResult])
$ocrWatch.Stop()
$generalMs = $ocrWatch.ElapsedMilliseconds
$software.Dispose()
$outStream.Dispose()
$stream.Dispose()
$lines = @($result.Lines | ForEach-Object { $_.Text })
$words = @(
    $lineId = 0
    foreach ($line in $result.Lines) {
        foreach ($word in $line.Words) {
            $box = $word.BoundingRect
            @{text=$word.Text; x=$box.X*$ratio; y=$box.Y*$ratio; w=$box.Width*$ratio; h=$box.Height*$ratio; line=$lineId}
        }
        $lineId++
    }
)
$png = [Convert]::ToBase64String($preview.GetBuffer(),0,[int]$preview.Length)
$preview.Dispose()
$width = $bitmap.Width
$height = $bitmap.Height
$regions = $null
if (!$TestWidth) {
    . (Join-Path $PSScriptRoot 'regions.ps1')
    $regions = Read-Regions $bitmap
    if ($regions.incomplete) {
        $bitmap.Dispose()
        Write-Output '{"error":"geometry"}'
        exit
    }
}
$centerLines = @()
if (!$TestWidth -and ($lines -match 'Köy merkezi|Village center|travian\.com/(dorf2\.php|village)')) {
    $centerLines = @(Read-Center $bitmap)
}
$bitmap.Dispose()
@{scan=$scanInfo; ocr_ms=$ocrWatch.ElapsedMilliseconds; general_ms=$generalMs;
  regional_ms=($ocrWatch.ElapsedMilliseconds-$generalMs); center_lines=$centerLines;
  regions=$regions; digest=$digest; lines=$lines; words=$words; png=$png; width=$width; height=$height} | ConvertTo-Json -Depth 4 -Compress
