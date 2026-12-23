param([string]$Dir,[string]$Out,[int]$Cols=3,[int]$W=640,[int]$H=360,[string]$Filter="*.png",[int]$Skip=0,[int]$Take=12)
Add-Type -AssemblyName System.Drawing
$files = Get-ChildItem $Dir.Split(';') -Filter $Filter | Sort-Object Name | Select-Object -Skip $Skip -First $Take
$rows=[math]::Ceiling($files.Count/$Cols)
$b=New-Object Drawing.Bitmap ($W*$Cols),($H*$rows); $g=[Drawing.Graphics]::FromImage($b); $g.InterpolationMode='HighQualityBicubic'
$font=New-Object Drawing.Font 'Arial',14; $i=0
foreach($f in $files){ $im=[Drawing.Image]::FromFile($f.FullName); $x=($i%$Cols)*$W; $y=[math]::Floor($i/$Cols)*$H; $g.DrawImage($im,$x,$y,$W,$H); $g.DrawString($f.BaseName,$font,[Drawing.Brushes]::Yellow,$x+4,$y+4); $im.Dispose(); $i++ }
$b.Save($Out,[Drawing.Imaging.ImageFormat]::Png)
