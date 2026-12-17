param([string]$Database='', [switch]$UseSavedAnnotations)
$ErrorActionPreference='Stop'
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
if (!$UseSavedAnnotations) {
 if (!$Database) { $Database=Join-Path $PSScriptRoot '../src/gaokao_reading_v0_3_3.sqlite' }
 $Database=(Resolve-Path $Database).Path
 if ((Get-FileHash $Database).Hash -ne '72FA8F23ED16D12FA1FD7369A41502ACC2853E3009207C34AF91C7847DFCF9CB') {throw 'Expected the original v0.3.3 file. Use -UseSavedAnnotations to run without it.'}
}
$dest=Join-Path (Split-Path $PSScriptRoot) ('A_replay_'+(Get-Date -Format yyyyMMdd_HHmmss))
New-Item -ItemType Directory $dest | Out-Null
Copy-Item "$PSScriptRoot/*.py","$PSScriptRoot/lemma_audit_22.csv","$PSScriptRoot/requirements.txt" $dest
Copy-Item "$PSScriptRoot/input","$PSScriptRoot/baseline","$PSScriptRoot/wheels" $dest -Recurse
# Stage the original shared modules only inside the private replay workspace.
Copy-Item "$PSScriptRoot/../../database/migrations/gaokao_upgrade_v0_3_1.py","$PSScriptRoot/../WordLens-Stage2/audit.py" $dest
Copy-Item "$PSScriptRoot/../output_v0_1_1/*.py" (Join-Path $dest 'baseline')
Push-Location $dest
try {
 function Invoke-ProjectPython {
    & $script:program @args
    if ($LASTEXITCODE -ne 0) {throw "Python exit code $LASTEXITCODE"}
 }
 $script:program='python'
 Invoke-ProjectPython -c "import sys; assert sys.version_info[:2]==(3,12) and sys.maxsize>2**32"
 Invoke-ProjectPython -m venv env
 $script:program=(Resolve-Path env/Scripts/python.exe).Path
 Invoke-ProjectPython -m pip install -r requirements.txt
 Invoke-ProjectPython -m pip check
 if ($UseSavedAnnotations) {
    Copy-Item "$PSScriptRoot/version_all.csv","$PSScriptRoot/version_diff.csv","$PSScriptRoot/masc_lemmas.csv.gz" .
 } else {
    Invoke-ProjectPython version_compare.py $Database
    Invoke-ProjectPython masc_lemmas.py
 }
 foreach ($step in @('lemma_kit.py','screen.py','compare.py','patterns.py','verify.py')) {Invoke-ProjectPython $step}
 Write-Output $dest
} finally {Pop-Location}
