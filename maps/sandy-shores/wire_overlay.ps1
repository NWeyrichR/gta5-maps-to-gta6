param($photo,$list,$out)
Add-Type -AssemblyName System.Drawing
$i=[Drawing.Bitmap]::FromFile($photo);$b=New-Object Drawing.Bitmap 1280,1440;$g=[Drawing.Graphics]::FromImage($b);$g.DrawImage($i,0,0,1280,720);$g.DrawImage($i,0,720,1280,720);$i.Dispose()
$g.TranslateTransform(0,720);$g.SetClip((New-Object Drawing.Rectangle 0,0,1280,720))
$col='Red','Lime','Cyan','Yellow','Magenta','Orange','White','DeepSkyBlue','HotPink','SpringGreen','Gold','Violet';$pen=@{};$n=0
foreach($l in Get-Content $list){$p=$l.Split(' ');if(!$pen[$p[0]]){$pen[$p[0]]=New-Object Drawing.Pen ([Drawing.Color]::FromName($col[$n%12])),1;$g.DrawString($p[0],(New-Object Drawing.Font 'Arial',14),(New-Object Drawing.SolidBrush ([Drawing.Color]::FromName($col[$n%12]))),5,(5+20*$n));$n++}
 $g.DrawLine($pen[$p[0]],[single]$p[2],[single]$p[3],[single]$p[4],[single]$p[5])}
$b.Save($out)
