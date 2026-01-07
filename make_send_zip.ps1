$src = (Get-Location).Path
$dst = Join-Path $src '..\diseasePredictor_for_send'
if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
New-Item -ItemType Directory -Path $dst | Out-Null
$excludeDirs = @("trained_model",".git")
$rd = $excludeDirs | ForEach-Object { Join-Path $src $_ }
$robocopyArgs = @($src, $dst, "/E")
foreach ($ed in $rd) { $robocopyArgs += "/XD"; $robocopyArgs += $ed }
$robocopyArgs += "/XF"; $robocopyArgs += "db.sqlite3"; $robocopyArgs += "*.pkl"
$robocopyArgs += "/NFL"; $robocopyArgs += "/NDL"; $robocopyArgs += "/NJH"; $robocopyArgs += "/NJS"; $robocopyArgs += "/NC"; $robocopyArgs += "/NS"; $robocopyArgs += "/NP"
& robocopy @robocopyArgs | Out-Null
$zipPath = Join-Path $src '..\diseasePredictor_send.zip'
Compress-Archive -Path (Join-Path $dst '*') -DestinationPath $zipPath -Force
$zip = Get-Item $zipPath
Write-Output $zip.FullName
Write-Output ("{0:N2} MB" -f ($zip.Length/1MB))
Remove-Item -Recurse -Force $dst -ErrorAction SilentlyContinue
