param([string[]]$Docs)
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
  foreach ($f in $Docs) {
    $doc = $word.Documents.Open($f, $false, $false)
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
    $doc.Fields.Update() | Out-Null
    $doc.Save()
    $pdf = [IO.Path]::ChangeExtension($f, '.pdf')
    $doc.SaveAs2([ref]$pdf, [ref]17)
    $pages = $doc.ComputeStatistics(2)
    $imgs = $doc.InlineShapes.Count
    $doc.Close([ref]0)
    "{0}: {1} páginas, {2} imágenes" -f [IO.Path]::GetFileName($f), $pages, $imgs
  }
} finally {
  $word.Quit()
  [Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
