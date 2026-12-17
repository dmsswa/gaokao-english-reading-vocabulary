$ErrorActionPreference='Stop'
$env:PYTHONUTF8='1'
$dest=Join-Path $PSScriptRoot ('replicate_'+(Get-Date -Format yyyyMMdd_HHmmss))
New-Item -ItemType Directory $dest | Out-Null
Push-Location $dest
try {
 function Invoke-CheckedPython {
   & $script:exe @args
   if ($LASTEXITCODE -ne 0) {throw "Python exited $LASTEXITCODE"}
 }
 New-Item -ItemType Directory work | Out-Null
 Copy-Item "$PSScriptRoot/*.py","$PSScriptRoot/history*.csv","$PSScriptRoot/requirements.txt" .
 Copy-Item "$PSScriptRoot/masc_500k_texts.zip" work
 if ((Get-FileHash "$PSScriptRoot/input.zip").Hash -ne '69074EACC5CBF3FEF2DD09DBD0EF4FC01AE07CA237712B89A41F5E2A707D39DA'){throw 'Input changed'}
 Expand-Archive -LiteralPath "$PSScriptRoot/input.zip" -DestinationPath inputs
 $T=(Resolve-Path inputs/gaokao_keyness_pilot_input_v0_1_1).Path
 Copy-Item "$T/target_pretagged" work/gaokao -Recurse
 $script:exe='python'
 Invoke-CheckedPython -c "import sys;assert sys.version_info[:2]==(3,12) and sys.maxsize>2**32"
 Invoke-CheckedPython -m venv env
 $script:exe=(Resolve-Path env/Scripts/python.exe).Path
 Invoke-CheckedPython download.py
 Invoke-CheckedPython -m pip install -r requirements.txt
 Invoke-CheckedPython -m pip check
 Invoke-CheckedPython kitrun.py
 Invoke-CheckedPython kitrun.py full $T
 Invoke-CheckedPython dispersion_all.py
 Invoke-CheckedPython experiment.py $T
 Invoke-CheckedPython validate.py
 Write-Output $dest
} finally { Pop-Location }
