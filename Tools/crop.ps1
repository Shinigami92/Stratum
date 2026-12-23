# Cuts pieces out of pictures at full size and puts them next to each other: crop.ps1 -Out sheet.png -Pieces "file|x|y|w|h;file|x|y|w|h" [-Zoom 2] [-Cols 2]
param([string]$Out, [string]$Pieces, [int]$Zoom = 1, [int]$Cols = 2)
Add-Type -AssemblyName System.Drawing
$list = @($Pieces.Split(';'))
$first = $list[0].Split('|')
[int]$cellW = [int]$first[3] * $Zoom
[int]$cellH = [int]$first[4] * $Zoom
[int]$rows = [math]::Ceiling($list.Count / $Cols)
$sheet = New-Object Drawing.Bitmap -ArgumentList ([int]($cellW * $Cols)), ([int]($cellH * $rows))
$g = [Drawing.Graphics]::FromImage($sheet); $g.InterpolationMode = 'NearestNeighbor'; $g.PixelOffsetMode = 'Half'
$i = 0
foreach ($piece in $list) {
    $f = $piece.Split('|')
    $image = [Drawing.Image]::FromFile($f[0])
    $to = New-Object Drawing.Rectangle -ArgumentList ([int](($i % $Cols) * $cellW)), ([int]([math]::Floor($i / $Cols) * $cellH)), $cellW, $cellH
    $g.DrawImage($image, $to, [int]$f[1], [int]$f[2], [int]($cellW / $Zoom), [int]($cellH / $Zoom), [Drawing.GraphicsUnit]::Pixel); $image.Dispose(); $i++
}
$sheet.Save($Out, [Drawing.Imaging.ImageFormat]::Png)
