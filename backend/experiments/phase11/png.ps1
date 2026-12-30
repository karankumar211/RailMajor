$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
$charts = Join-Path $PSScriptRoot charts
$panels = Get-Content -Raw (Join-Path $charts source.json) | ConvertFrom-Json
foreach ($p in $panels) {
    $bitmap = [Drawing.Bitmap]::new(3240, (3*$p.height))
    $bitmap.SetResolution(300,300)
    $g = [Drawing.Graphics]::FromImage($bitmap)
    $g.ScaleTransform(3,3)
    $g.Clear([Drawing.Color]::White)
    $g.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $title = [Drawing.Font]::new("Arial",32,[Drawing.FontStyle]::Bold,[Drawing.GraphicsUnit]::Pixel)
    $font = [Drawing.Font]::new("Arial",20,[Drawing.GraphicsUnit]::Pixel)
    $ink = [Drawing.Brushes]::MidnightBlue
    $g.DrawString($p.title,$title,$ink,30,17)
    $g.DrawString($p.unit,$font,$ink,30,66)
    if ($p.points) {
        $g.DrawLine([Drawing.Pens]::Gray,100,130,100,560)
        $g.DrawLine([Drawing.Pens]::Gray,100,560,1000,560)
        if ($p.identity) { $g.DrawLine([Drawing.Pens]::Sienna,100,560,1000,130) }
        foreach ($pair in $p.points) {
            $g.FillEllipse([Drawing.Brushes]::Teal,[float]($pair[0]-3),[float]($pair[1]-3),6,6)
        }
        $g.DrawString($p.ymax,$font,$ink,10,125)
        $g.DrawString($p.xmax,$font,$ink,950,567)
        $g.DrawString("0",$font,$ink,80,567)
    } else {
    $g.DrawLine([Drawing.Pens]::Gray,[float]$p.zero,115,[float]$p.zero,($p.height-66))
    foreach ($r in $p.bars) {
        $brush = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($r.color))
        $g.DrawString($r.label,$font,$ink,30,($r.y-13))
        $g.FillRectangle($brush,[float]$r.x,($r.y-13),[float]$r.width,26)
        $g.DrawString($r.text,$font,$ink,895,($r.y-13))
        $brush.Dispose()
    }
    }
    $g.DrawString("RailOpt AI   /   Phase 11 precedence   /   "+$p.number,$font,$ink,30,($p.height-47))
    $bitmap.Save((Join-Path $charts ($p.number+".png")),[Drawing.Imaging.ImageFormat]::Png)
    $title.Dispose()
    $font.Dispose()
    $g.Dispose()
    $bitmap.Dispose()
}


