# Zamanlanmış görev bunu çalıştırır: tara, değiştiyse yayınla.
$ErrorActionPreference='Continue'
Set-Location 'C:\Users\Bestami\Desktop\fizyo-ilan'
$env:PYTHONUTF8='1'
& 'C:\Users\Bestami\AppData\Local\Programs\Python\Python313\python.exe' tara.py *> son-tarama.log
if ($LASTEXITCODE -ne 0) { exit 1 }
git add docs/ilanlar.json
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { git commit -qm 'ilanlar güncellendi' }
git push -q
if ($LASTEXITCODE -ne 0) { 'PUSH BASARISIZ' | Out-File son-tarama.log -Append; exit 2 }
