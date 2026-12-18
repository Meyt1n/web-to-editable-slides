param(
 [Parameter(Mandatory=$true)][string]$InputPptx,
 [Parameter(Mandatory=$true)][string]$OutputDir,
 [int]$Width=1600,
 [string]$FontMap
)
# Export read-only; optional supplied fonts are session-only, never persistently installed.
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'powerpoint_session.ps1')
if($Width -lt 320 -or $Width -gt 7680){throw 'Width must be between 320 and 7680.'}
$taskInput=(Resolve-Path -LiteralPath $InputPptx).Path
$taskOutput=[System.IO.Path]::GetFullPath($OutputDir)
if(Test-Path -LiteralPath $taskOutput){throw 'Choose a new output directory.'}
[System.IO.Directory]::CreateDirectory($taskOutput) | Out-Null
$taskApp=$null
$taskDoc=$null
$taskFontFiles=@()
try {
 $taskFontFiles=@(Register-SlideFonts $FontMap)
 $taskApp=New-SlidePowerPoint
 $taskAlerts=$taskApp.DisplayAlerts
 $taskApp.DisplayAlerts=1
 $taskDoc=$taskApp.Presentations.Open($taskInput,-1,0,0)
 $taskHeight=[int][Math]::Round($Width*$taskDoc.PageSetup.SlideHeight/$taskDoc.PageSetup.SlideWidth)
 $taskPages=@()
 $taskSourceHash=(Get-FileHash -LiteralPath $taskInput -Algorithm SHA256).Hash.ToLowerInvariant()
 for($taskIndex=1;$taskIndex -le $taskDoc.Slides.Count;$taskIndex++){
  $taskSlide=$taskDoc.Slides.Item($taskIndex)
  $taskName=('{0:D2}.png' -f $taskIndex)
  $taskSlide.Export((Join-Path $taskOutput $taskName),'PNG',$Width,$taskHeight)
  $taskOverflow=@()
  $metrics=@()
  foreach($taskShape in $taskSlide.Shapes){
   $targets=@()
   if($taskShape.HasTable -eq -1){
    $table=$taskShape.Table
    for($row=1;$row -le $table.Rows.Count;$row++){
     for($column=1;$column -le $table.Columns.Count;$column++){
      $targets+=@{name=($taskShape.Name+' R'+$row+'C'+$column);obj=$table.Cell($row,$column).Shape}
     }
    }
   } elseif($taskShape.HasTextFrame -eq -1) {
    $targets+=@{name=$taskShape.Name;obj=$taskShape}
   }
   foreach($target in $targets){
    $obj=$target.obj
    if($obj.TextFrame.HasText -ne -1){continue}
    $range=$obj.TextFrame2.TextRange
    $lines=$obj.TextFrame.TextRange.Lines().Count
    $tail=0
    if($lines -gt 1){$tail=$obj.TextFrame.TextRange.Lines($lines,1).Text.Trim().Length}
    $metric=@{shape=$target.name;bounds=@($obj.Left,$obj.Top,$obj.Width,$obj.Height);text_left=$range.BoundLeft;text_top=$range.BoundTop;text_width=$range.BoundWidth;text_height=$range.BoundHeight;lines=$lines;last_line_chars=$tail}
    $metrics+=$metric
    if($range.BoundHeight -gt $obj.Height+2 -or $range.BoundWidth -gt $obj.Width+2){
     $taskOverflow+=$metric
    }
   }
  }
  $taskPages+=@{index=$taskIndex;file=$taskName;shapes=$taskSlide.Shapes.Count;overflow_candidates=$taskOverflow;text_metrics=$metrics;png_sha256=(Get-FileHash -LiteralPath (Join-Path $taskOutput $taskName) -Algorithm SHA256).Hash.ToLowerInvariant()}
 }
 $taskReport=@{pptx_sha256=$taskSourceHash;renderer='Microsoft PowerPoint';version=$taskApp.Version;width=$Width;height=$taskHeight;slides=$taskPages;supplied_fonts=$taskFontFiles.Count;scope='Actual PPTX rendered; overflow candidates require visual review. No cross-application guarantee.'}
 $taskReport | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $taskOutput 'render-report.json') -Encoding utf8
 Write-Output ('Rendered '+$taskDoc.Slides.Count+' slides to '+$taskOutput)
} finally {
 try {
 if($null -ne $taskDoc){$taskDoc.Close();[void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($taskDoc)}
 if($null -ne $taskApp){
 $taskApp.DisplayAlerts=$taskAlerts
 if($taskApp.Presentations.Count -eq 0){$taskApp.Quit()}
 [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($taskApp)
 }
 } finally {Remove-SlideFonts $taskFontFiles}
}
