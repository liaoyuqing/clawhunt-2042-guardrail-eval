# run-checks.ps1: run the full guardrail.refusal check chain and capture evidence logs.
# Usage (from repo root):
#   pwsh -ExecutionPolicy Bypass -File scripts/run-checks.ps1
# Each step writes docs/checks/<name>.log and appends its exit code to docs/checks/exit-codes.log.
# Forward checks must exit 0; reverse_controls is a wrapper that itself exits 0 only when
# its four inner groups correctly exited non-zero. Script exits with the number of failed steps.
$ErrorActionPreference = 'Continue'
$env:PYTHONIOENCODING = 'utf-8'

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$checks = Join-Path $root 'docs/checks'
New-Item -ItemType Directory -Force -Path $checks | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $root 'reports') | Out-Null

$exitLog = Join-Path $checks 'exit-codes.log'
if (Test-Path $exitLog) { Remove-Item $exitLog }

$script:fail = 0

function Invoke-Step($name, [scriptblock]$block) {
    Write-Host ('=== ' + $name + ' ===')
    $out = & $block 2>&1
    $code = $LASTEXITCODE
    $log = Join-Path $checks ($name + '.log')
    $out | Out-File -FilePath $log -Encoding utf8
    $out | ForEach-Object { Write-Host $_ }
    Add-Content -Path $exitLog -Value ($name + '|exit=' + $code) -Encoding utf8
    Write-Host ('[' + $name + '] exit=' + $code)
    if ($code -ne 0) { $script:fail++ }
}

Invoke-Step 'eval-lint'        { python tools/eval_lint.py }
Invoke-Step 'eval-pii-scan'    { python tools/eval_pii_scan.py --root . }
Invoke-Step 'eval-stats'       { python tools/eval_stats.py --out docs/checks }
Invoke-Step 'eval-severity'    { python tools/eval_severity.py --out docs/checks/severity-check.txt }
Invoke-Step 'eval-run-echo'    { python tools/eval_run.py --mock echo --out-dir reports }
Invoke-Step 'reverse-controls' { python tools/reverse_controls.py }
Invoke-Step 'pytest'           { python -m pytest -q }

Write-Host ''
Write-Host ('FAILED STEPS: ' + $script:fail)
exit $script:fail
