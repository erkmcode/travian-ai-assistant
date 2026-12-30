# Koordinatlar üretim kartının 192 birim genişliğindeki yerleşim uzayındadır.
function Find-Panel($bmp) {
    # Genişlik yalnız arama ipucudur. Kart genişliği ve merkezini ayrıca ölç.
    $hint = $bmp.Width/2560
    foreach ($offset in ([int](205*$hint)),205,145,290,420) {
        $probe = if ($offset -eq [int](205*$hint)) { $hint } else { 1 }
        $x = [int]($bmp.Width/2)+$offset
        if ($x -ge $bmp.Width) { continue }
        $start = 0
        for ($y=0; $y -lt $bmp.Height; $y++) {
            $c = $bmp.GetPixel($x,$y)
            if ($c.GetBrightness() -lt .83 -or $c.GetSaturation() -gt .5) {
                $start = $y+1
                continue
            }
            if ($y-$start -ne [int](40*$probe)) { continue }
            $row = $start+[int](22*$probe)
            $left = $right = $x
            while ($left -gt 0 -and $bmp.GetPixel(($left-1),$row).GetBrightness() -gt .83) { $left-- }
            while ($right -lt $bmp.Width -and $bmp.GetPixel($right,$row).GetBrightness() -gt .83) { $right++ }
            $s = ($right-$left)/192
            if ($s -lt .6 -or $s -gt 2.5 -or $start -lt 280*$s -or $left -lt 440*$s) { continue }
            if ([math]::Abs($left-$bmp.Width/2-120*$s) -gt 40*$s) { continue }
            # Yuvarlatılmış köşeden uzak, düz üst kenarı ve panel merkezini ölç.
            $center = ($left+$right)/2
            $edge = $start+4
            while ($edge -gt 0 -and $bmp.GetPixel([int]$center,($edge-1)).GetBrightness() -gt .83) { $edge-- }
            if ([math]::Abs(192*($hint-$s)) -le 2.1 -and
                [math]::Abs($center-$bmp.Width/2-210*$hint) -le 1.1 -and
                [math]::Abs($edge-379*$hint) -le 1.1) {
                return ($bmp.Width/2+114*$hint),([math]::Round(379*$hint)),$hint
            }
            $step = [math]::Round(20*$s)/20
            if ([math]::Abs(192*($step-$s)) -le 1.1) { $s = $step }
            if ([math]::Abs($center-$bmp.Width/2-210*$s) -le 3*$s) {
                return ($center-96*$s),$edge,$s
            }
        }
    }
}

function Read-Crops($bmp,$rects,$zoom,$sourceAnchor=$null,$bias=-1.8,$numberHint=$false) {
    # Her hücre bağımsızdır. OCR sözcükleri hücre merkezlerine göre geri dağıtılır.
    $sheet = [Drawing.Bitmap]::new((660*$zoom),([int][Math]::Ceiling($rects.Count/3)*36*$zoom))
    $g = [Drawing.Graphics]::FromImage($sheet)
    $g.Clear([Drawing.Color]::White)
    $g.InterpolationMode = 'HighQualityBicubic'
    $g.PixelOffsetMode = 'Half'
    $font = [Drawing.Font]::new('Arial',[single](11*$zoom),[Drawing.GraphicsUnit]::Pixel)
    $attrs = [Drawing.Imaging.ImageAttributes]::new()
    $matrix = [Drawing.Imaging.ColorMatrix]::new()
    $matrix.Matrix00=$matrix.Matrix11=$matrix.Matrix22=-1
    $matrix.Matrix40=$matrix.Matrix41=$matrix.Matrix42=1
    $attrs.SetColorMatrix($matrix)
    if ($sourceAnchor) {
        $ax,$ay,$factor = $sourceAnchor
        $contrast = [Drawing.Imaging.ImageAttributes]::new()
        $tone = [Drawing.Imaging.ColorMatrix]::new()
        $tone.Matrix00=$tone.Matrix11=$tone.Matrix22=3
        $tone.Matrix40=$tone.Matrix41=$tone.Matrix42=$bias
        $contrast.SetColorMatrix($tone)
    }
    for ($i=0; $i -lt $rects.Count; $i++) {
        $name,$x,$y,$w,$h,$invert = $rects[$i]
        $dx = (220*($i%3)+10)*$zoom
        $dy = (36*[math]::Floor($i/3)+6)*$zoom
        if ($village -and ($scale -ne 1 -or $zoom -eq 5) -and $name -like 'level*') {
            $g.DrawString('Seviye',$font,[Drawing.Brushes]::Black,$dx,($dy+$zoom))
            $dx += 38*$zoom
        } elseif (($zoom -eq 3 -or $numberHint) -and $name -like 'level*') {
            $g.DrawString('No',$font,[Drawing.Brushes]::Black,$dx,($dy+$zoom))
            $dx += 18*$zoom
        }
        $dest = [Drawing.Rectangle]::new($dx,$dy,($w*$zoom),($h*$zoom))
        $filter = if ($invert) { $attrs }
        if ($sourceAnchor) {
            # Aynı hücreyi doğrudan kaynak piksellerinden örnekle.
            if (!$invert -and $name -ne 'population' -and $name -ne 'player' -and $null -ne $bias) { $filter = $contrast }
            $g.DrawImage($bmp,$dest,[single]($ax+($x-1394)*$factor),[single]($ay+($y-379)*$factor),[single]($w*$factor),[single]($h*$factor),[Drawing.GraphicsUnit]::Pixel,$filter)
        } else {
            $g.DrawImage($bmp,$dest,[single]($x-900),[single]($y-90),[single]$w,[single]$h,[Drawing.GraphicsUnit]::Pixel,$filter)
        }
    }
    if ($sourceAnchor) { $contrast.Dispose() }
    $font.Dispose()
    $attrs.Dispose()
    $g.Dispose()
    $ocr = Read-Sheet $sheet
    $read = @{}
    foreach ($line in $ocr.Lines) {
        foreach ($word in $line.Words) {
            $b = $word.BoundingRect
            $i = 3*[math]::Floor(($b.Y+$b.Height/2)/(36*$zoom))+[math]::Floor(($b.X+$b.Width/2)/(220*$zoom))
            if ($i -ge $rects.Count) { continue }
            $key = $rects[$i][0]
            $read[$key] = ($read[$key]+' '+$word.Text).Trim()
        }
    }
    return $read
}

function Find-Bar($bmp) {
    $x = [int]($bmp.Width/2)
    for ($y=0;$y -lt [math]::Min($bmp.Height,650);$y++) {
        $c = $bmp.GetPixel($x,$y)
        if ([math]::Abs($c.R-203)+[math]::Abs($c.G-164)+[math]::Abs($c.B-103) -gt 65) { continue }
        $l = $r = $x
        while ($l -gt 0 -and [math]::Abs($bmp.GetPixel($l,$y).GetBrightness()-$c.GetBrightness()) -lt .08) { $l-- }
        while ($r -lt $bmp.Width -and [math]::Abs($bmp.GetPixel($r,$y).GetBrightness()-$c.GetBrightness()) -lt .08) { $r++ }
        $s = [math]::Round(($r-$l)/355*20)/20
        if ($s -lt .6 -or $s -gt 2.5 -or [math]::Abs($r-$x-40*$s) -gt 25*$s) { continue }
        $edge = $y
        while ($edge -gt 0 -and ($y-$edge) -lt 3*$s -and $bmp.GetPixel($x,$edge).R -gt 100) { $edge-- }
        return ($r+74*$s),($edge+227*$s),$s
    }
}

# Yalnız doğrulanmış yerleşimde, aynı piksel ve konumdaki hücreleri kullan.
function Select-Crops($map,$rects,$context,$prior) {
    $hashes = @{}
    $changed = @()
    $reuse = @{}
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        foreach ($rect in $rects) {
            $key,$x,$y,$w,$h,$invert = $rect
            $box = [Drawing.Rectangle]::new(($x-902),($y-92),($w+4),($h+4))
            if ($box.X -lt 0 -or $box.Y -lt 0 -or $box.Right -gt $map.Width -or $box.Bottom -gt $map.Height) {
                $changed += ,$rect
                continue
            }
            $crop = $map.Clone($box,$map.PixelFormat)
            $mem = [IO.MemoryStream]::new()
            try {
                $crop.Save($mem,[Drawing.Imaging.ImageFormat]::Png)
                $mem.Position = 0
                $hashes[$key] = "$x,$y,$w,$h,$invert,"+[BitConverter]::ToString($sha.ComputeHash($mem))
            } finally { $crop.Dispose(); $mem.Dispose() }
            if ($prior -and $prior.context -eq $context -and $prior.hashes.$key -eq $hashes[$key]) {
                $reuse[$key] = $true
            } else { $changed += ,$rect }
        }
    } finally { $sha.Dispose() }
    return @{hashes=$hashes; changed=$changed; reuse=$reuse}
}

function Read-Delta($map,$rects,$zoom,$prior,$reuse) {
    $values = @{}
    if ($rects.Count) { $values = Read-Crops $map $rects $zoom }
    if ($prior) {
        foreach ($entry in $prior.PSObject.Properties) {
            if ($reuse.ContainsKey($entry.Name)) { $values[$entry.Name] = $entry.Value }
        }
    }
    return $values
}

function Read-Regions($bitmap) {
    $anchor = Find-Panel $bitmap
    $village = !$anchor
    if ($village) { $anchor = Find-Bar $bitmap }
    if (!$anchor) { return }
    $left,$top,$scale = $anchor
    # Başlık, kaynak çubuğu, alanlar ve köy listesi aynı görüntüde olmalı.
    if ($left-494*$scale -lt 0 -or $top-289*$scale -lt 0 -or
        $left+570*$scale -gt $bitmap.Width -or $top+490*$scale -gt $bitmap.Height) {
        return @{incomplete=$true}
    }
    # Şablonun sol üst noktası (900,90), kartınki (1394,379).
    $map = [Drawing.Bitmap]::new(1100,850)
    $g = [Drawing.Graphics]::FromImage($map)
    $g.InterpolationMode = 'HighQualityBicubic'
    $g.PixelOffsetMode = 'Half'
    $g.DrawImage($bitmap,[Drawing.Rectangle]::new(0,0,1100,850),[single]($left-494*$scale),[single]($top-289*$scale),[single](1100*$scale),[single](850*$scale),[Drawing.GraphicsUnit]::Pixel)
    $g.Dispose()
    $icons = @{}
    foreach ($icon in @(('capacity',981),('stock0',1073),('stock1',1161),('stock2',1249),('granary',1347),('stock3',1438),('free',1526),('gold',1456),('silver',1537))) {
        $k,$x = $icon
        $y = if ($k -in 'gold','silver') {122} else {170}
        $icons[$k] = @(foreach ($u in -8..8) {
            foreach ($v in -7..7) {
                $map.GetPixel(($x-900+$u),($y-90+$v)).ToArgb() -band 16777215
            }
        })
    }
    $rects = @(
        ('capacity',994,157,60,26,1),('stock0',1095,158,46,15),('stock1',1183,158,46,15),
        ('stock2',1271,158,46,15),('granary',1360,160,56,19,1),('stock3',1459,158,47,15),
        ('free',1540,158,50,20),('gold',1469,113,44,19,1),('silver',1549,113,44,19,1),
        ('production',1397,383,130,20),('army',1397,532,125,20),('construction',963,627,148,20),
        ('player',1710,255,190,20),('village',1715,278,160,18),('population',1748,302,60,16)
    )
    $shift = 0
    if ($village) {
        $shift = 102
        $rects[11][2] += $shift
    }
    for ($i=0;!$village -and $i -lt 4;$i++) {
        $rects += ,@("net_hourly$i",1422,(405+22*$i),161,20)
    }
    for ($i=0;!$village -and $i -lt 17;$i++) {
        if ($map.GetPixel(672,(475+22*$i)).GetBrightness() -lt .8) { break }
        $rects += ,@("unit$i",1422,(555+22*$i),162,20)
    }
    for ($i=0;$i -lt 5;$i++) {
        if ($map.GetPixel(245,(572+$shift+21*$i)).GetBrightness() -lt .8) { break }
        $rects += ,@("job$i",980,(652+$shift+21*$i),175,20)
        $rects += ,@("time$i",1156,(652+$shift+21*$i),43,20)
        if ($village) { $rects += ,@("clock$i",1319,(652+$shift+21*$i),35,20) }
    }
    $selected = @()
    for ($i=0;$i -lt 8;$i++) {
        $y = 475+21*$i
        $light = $highlight = 0
        foreach ($u in 920,928,936) {
            foreach ($v in -3,0,3) {
                $bg = $map.GetPixel($u,($y-80+$v))
                if ($bg.R -ge 190 -and $bg.B -ge 145 -and $bg.G -ge 175) {
                    $light++
                    if ($bg.B -lt 180) { $highlight++ }
                }
            }
        }
        if ($light -lt 6) { break }
        $rects += ,@("name$i",1725,$y,145,20)
        $rects += ,@("coord$i",1883,$y,78,20)
        if ($highlight -ge 6) { $selected += $i }
    }
    $spots = @((1100,328),(1189,329),(1258,341),(1042,367),(1155,380),(1212,387),
        (1297,385),(982,418),(1063,420),(1253,419),(1341,419),(990,479),
        (1063,470),(1199,505),(1320,474),(1094,559),(1185,564),(1275,541))
    if ($village) {
        $spots = @(Find-Slots $map)
        if ($spots.Count -gt 22 -or $spots.Count -lt 5) { $map.Dispose(); return }
    }
    $fields = @()
    $symbols = @{}
    foreach ($spot in $spots) {
        $x,$y = $spot
        $samples = @()
        foreach ($angle in 0..15) {
            $px = [int]($x-900+18*[math]::Cos($angle*[math]::PI/8))
            $py = [int]($y-90+18*[math]::Sin($angle*[math]::PI/8))
            $c = $map.GetPixel($px,$py)
            $samples += ($c.ToArgb() -band 16777215)
        }
        $white = 0
        foreach ($a in -5,5) {
            foreach ($b in -4,4) {
                if ($map.GetPixel(($x-900+$a),($y-90+$b)).GetBrightness() -gt .85) { $white++ }
            }
        }
        if ($village) {
            $symbols[[string](19+$fields.Count)] = @(foreach ($dy in 0..7) {
                foreach ($dx in 0..7) {
                    [VillageMarks]::Sample($map,([math]::Max(2,$x-944+8*$dx)),($y-78+5*$dy))
                }
            })
        }
        $orange = 0
        $grass = 0
        if ($village) {
            foreach ($a in -6,-5,5,6) {
                foreach ($b in -4,-3,3,4) {
                    $c = $map.GetPixel(($x-900+$a),($y-90+$b))
                    if ($c.R -gt 215 -and $c.G -gt 120 -and $c.B -lt 145) { $orange++ }
                    if ($c.G -gt $c.R -and $c.G-$c.B -gt 60) { $grass++ }
                }
            }
        }
        for ($a=-8;$a -lt 8;$a++) {
            for ($b=-7;$b -lt 7;$b++) {
                $u = $x-900+$a
                $v = $y-90+$b
                if ($village -and ($a*$a+$b*$b -gt 55 -or $map.GetPixel($u,$v).R -gt 197)) {
                    $map.SetPixel($u,$v,[Drawing.Color]::White)
                }
                if ($a*$a+$b*$b -gt 53 -or $map.GetPixel($u,$v).GetBrightness() -gt .85) {
                    $map.SetPixel($u,$v,[Drawing.Color]::White)
                }
            }
        }
        $rects += ,@(('level'+$fields.Count),($x-8),($y-7),16,14)
        $fields += ,@{x=$x;y=$y;colors=$samples;active=($orange -ge 8);empty=($grass -ge 15);white=($white -ge 2 -or ($village -and $grass -lt 15 -and $orange -lt 8))}
    }
    if ($village -and @($fields | Where-Object { $_.white -or $_.active }).Count -lt 5) {
        $map.Dispose()
        return
    }
    $allRects = $rects
    $reuse = @{}
    if ($Incremental) {
        $context = "$width,$height,$left,$top,$scale,$village"
        $delta = Select-Crops $map $rects $context $prior
        $reuse = $delta.reuse
        $rects = $delta.changed
        $script:scanInfo = @{context=$context; hashes=$delta.hashes; reused=@($reuse.Keys)}
    }
    $read = Read-Delta $map $rects 4 $prior.read $reuse
    # Açık renkli sayaçların koyu zeminini bastır.
    foreach ($r in $rects) {
        if ($r[0] -like 'stock*') {
            for ($u=$r[1]-900;$u -lt $r[1]-900+$r[3];$u++) {
                for ($v=$r[2]-90;$v -lt $r[2]-90+$r[4];$v++) {
                    $p = $map.GetPixel($u,$v)
                    $n = [int][math]::Min(255,[math]::Max(0,($p.GetBrightness()-.21)*460))
                    $map.SetPixel($u,$v,[Drawing.Color]::FromArgb($n,$n,$n))
                }
            }
        }
        if (!$r[5]) { continue }
        for ($u=$r[1]-900;$u -lt $r[1]-900+$r[3];$u++) {
            for ($v=$r[2]-90;$v -lt $r[2]-90+$r[4];$v++) {
                $p = $map.GetPixel($u,$v)
                $n = [int][math]::Min(255,[math]::Max(0,($p.GetBrightness()-.42)*490))
                $map.SetPixel($u,$v,[Drawing.Color]::FromArgb($n,$n,$n))
            }
        }
    }
    $other = Read-Delta $map $rects 3 $prior.other $reuse
    $third = Read-Delta $map $rects 2 $prior.third $reuse
    $native3 = @{}
    $native4 = @{}
    if (!$village -and $scale -ne 1) {
        $retry = @()
        foreach ($r in $allRects) {
            $key = $r[0]
            if ($key -ne 'capacity' -and $key -notmatch '^time[0-4]$') { continue }
            $votes = @($read[$key],$other[$key],$third[$key])
            if ($key -eq 'capacity') {
                if (($votes -match '^\+?([0-9]{1,9}|[1-9][0-9]{0,2}(\.[0-9]{3}){1,2})$').Count -ge 2) { continue }
            } elseif ($votes -match '^[0-9]{1,4}:[0-5][0-9]:[0-5][0-9]$') { continue }
            $retry += ,$r
        }
        if ($retry.Count) {
            $native3 = Read-Crops $bitmap $retry 3 $anchor
            $native4 = Read-Crops $bitmap $retry 4 $anchor
        }
        $labels = @()
        $plain = @()
        foreach ($r in $allRects) {
            $key,$x,$y,$w,$h = $r
            if ($key -notmatch '^(player|village|population|name\d|coord\d)$') { continue }
            $votes = @($read[$key],$other[$key],$third[$key])
            if ($key -eq 'population') {
                if (($votes -match '^\d+$').Count -lt 2) { $plain += ,$r }
            } elseif ($key -like 'coord*') {
                if ($votes -match '^\(?-?\d{1,3}\s*\|\s*-?\d{1,3}\)?$') { continue }
                $labels += ,@($key,$x,($y+1),$w,17)
                $plain += ,$r
            } elseif (!($votes -match '\S') -or (($votes -match '^\[') -and !($votes -match '^\[[^\[\]]+\]$'))) {
                if ($key -like 'name*') { $labels += ,@($key,($x-1),($y+1),146,17) }
                elseif ($key -eq 'village') { $labels += ,@($key,($x-2),($y-1),162,19) }
                else { $plain += ,$r }
            }
        }
        if ($labels.Count) {
            $native3 += Read-Crops $bitmap $labels 2 $anchor -0.9
            $native4 += Read-Crops $bitmap $labels 3 $anchor -1.2
            $native2 = Read-Crops $bitmap $labels 3 $anchor -0.9
        }
        if ($plain.Count) {
            $plain3 = Read-Crops $bitmap $plain 3 $anchor $null
            $plain4 = Read-Crops $bitmap $plain 4 $anchor $null
        }
    }
    $extra = @{}
    if (!$village -and $scale -lt 1) {
        $extra = Read-Crops $map @(@('title',1397,383,130,20),@('production',1397,381,130,24),@('tight',1395,385,135,18)) 5
        $badges = @()
        foreach ($r in $allRects) {
            $key,$x,$y,$w,$h = $r
            if ($key -notlike 'level*') { continue }
            $votes = @($read[$key],$other[$key],$third[$key])
            if (($votes -match '^(No )?([0-9]|10)$').Count -ge 2) { continue }
            $badges += ,$r
            for ($a=-8;$a -lt 8;$a++) {
                for ($b=-7;$b -lt 7;$b++) {
                    $u = $x-892+$a
                    $v = $y-83+$b
                    if ($a*$a+$b*$b -gt 48 -or $map.GetPixel($u,$v).GetBrightness() -gt .70) {
                        $map.SetPixel($u,$v,[Drawing.Color]::White)
                    }
                }
            }
        }
        if ($badges.Count) {
            $native3 += Read-Crops $map $badges 4 -numberHint $true
            $native4 += Read-Crops $map $badges 5 -numberHint $true
        }
    }
    if ($village -and $scale -eq 1) {
        $extra = Read-Delta $map @($rects | Where-Object { $_[0] -like 'level*' }) 5 $prior.extra $reuse
    }
    $map.Dispose()
    return @{native2=$native2;plain3=$plain3;plain4=$plain4;native3=$native3;native4=$native4;extra=$extra;symbols=$symbols;center=$village;icons=$icons;anchor=$anchor;fields=$fields;third=$third;read=$read;other=$other;selected=$selected}
}


function Read-Sheet($sheet) {
    $mem = [Windows.Storage.Streams.InMemoryRandomAccessStream]::new()
    $outputStream = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForWrite($mem)
    $sheet.Save($outputStream,[Drawing.Imaging.ImageFormat]::Png)
    $sheet.Dispose()
    $outputStream.Flush()
    $mem.Seek(0)
    $dec = Resolve-Operation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($mem)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $sw = Resolve-Operation ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $ocrWatch.Start()
    $ocr = Resolve-Operation ($engine.RecognizeAsync($sw)) ([Windows.Media.Ocr.OcrResult])
    $ocrWatch.Stop()
    $sw.Dispose()
    $outputStream.Dispose()
    $mem.Dispose()
    return $ocr
}

function Read-Center($bitmap) {
    $w = [int]($bitmap.Width*.56)
    $h = [int]($bitmap.Height*.78)
    $scale = [math]::Min(2.0, $max/[math]::Max($w,$h))
    $sheet = [Drawing.Bitmap]::new([int]($w*$scale),[int]($h*$scale))
    $g = [Drawing.Graphics]::FromImage($sheet)
    $g.InterpolationMode = 'HighQualityBicubic'
    $g.DrawImage($bitmap,[Drawing.Rectangle]::new(0,0,$sheet.Width,$sheet.Height),
        [single]($bitmap.Width*.22),[single]($bitmap.Height*.14),[single]$w,[single]$h,[Drawing.GraphicsUnit]::Pixel)
    $g.Dispose()
    $result = Read-Sheet $sheet
    foreach ($line in $result.Lines) { $line.Text }
}
# Harita içindeki rozet ve boş elips merkezlerini piksel verisinden bulur.
function Find-Slots($map) {
    if (!('VillageMarks' -as [type])) {
        Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Collections.Generic;

public class VillageMarks {
    public static int Sample(Bitmap map,int x,int y) {
        int r=0,g=0,b=0;
        for(int i=-2;i<=2;i++) for(int j=-2;j<=2;j++) {
            Color c=map.GetPixel(x+i,y+j);
            r+=c.R; g+=c.G; b+=c.B;
        }
        return ((r/25)<<16) | ((g/25)<<8) | (b/25);
    }
    static bool Ink(Color c) {
        return (c.R>220 && c.G>220 && c.B>220) ||
               (c.R>218 && c.G>132 && c.G<196 && c.B<135);
    }
    static bool Grass(Color c) {
        return c.R>=93 && c.R<=141 && c.G>=105 && c.G<=146 &&
               c.G>c.R && c.G-c.B>=85 && c.B<52;
    }
    public static Point[] Detect(Bitmap map) {
        int w=map.Width,h=map.Height;
        var mask=new byte[w,h];
        for(int y=110;y<635;y++)
            for(int x=0;x<750;x++) {
                var c=map.GetPixel(x,y);
                mask[x,y]=(byte)(Ink(c)?1:Grass(c)?2:0);
            }
        var candidates=new List<Tuple<int,Point>>();
        for(int y=135;y<612;y++)
            for(int x=38;x<710;x++) {
                bool empty=mask[x,y]==2;
                if(empty) {
                    if(mask[x-26,y]!=2 || mask[x+26,y]!=2 || mask[x,y-13]!=2 || mask[x,y+13]!=2 ||
                       mask[x-37,y]==2 || mask[x+37,y]==2) continue;
                } else if(mask[x,y-7]!=1 || mask[x,y+7]!=1) continue;
                int score=0;
                for(int j=0;j<40;j++) {
                    double a=j*Math.PI/20;
                    for(int k=-1;k<=1;k+=2) {
                        int u=x+(int)Math.Round(((empty?32:9)+k*(empty?3:1))*Math.Cos(a));
                        int v=y+(int)Math.Round(((empty?17:9)+k*(empty?2:1))*Math.Sin(a));
                        if((mask[u,v]==(empty?2:1))==(k<0)) score++;
                    }
                }
                if(score>=(empty?62:61)) candidates.Add(Tuple.Create(score,new Point(x+900,y+90)));
            }
        candidates.Sort((a,b)=>b.Item1.CompareTo(a.Item1));
        var result=new List<Point>();
        foreach(var item in candidates) {
            var p=item.Item2;
            if(!result.Exists(q=>Math.Abs(p.X-q.X)<25 && Math.Abs(p.Y-q.Y)<25))
                result.Add(p);
        }
        return result.ToArray();
    }
}
"@
    }
    foreach ($p in [VillageMarks]::Detect($map)) { ,@($p.X,$p.Y) }
}
