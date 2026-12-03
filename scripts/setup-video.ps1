# Native Windows. Run from PowerShell; Python 3.12 must already be installed.
param([switch]$Apply, [string]$Python = 'py')
$ErrorActionPreference = 'Stop'
$runner = Join-Path $PSScriptRoot 'video.py'
$extra = @()
if ($Apply) { $extra = @('--apply') }
$pythonArgs = @()
if ($Python -eq 'py') { $pythonArgs = @('-3.12') }
& $Python @pythonArgs $runner verify
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Python @pythonArgs $runner tools @extra
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Python @pythonArgs $runner install @extra
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Output 'Keep this checkout. Next: py -3.12 scripts/video.py doctor; then open a new Codex chat.'
