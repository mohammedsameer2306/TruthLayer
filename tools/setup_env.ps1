param(
    [string]$Python = "",
    [string]$VenvPath = ".venv"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $ProjectRoot

if (-not $Python) {
    $Candidates = @("py -3.12", "py -3.11", "py -3.10", "python")
    foreach ($Candidate in $Candidates) {
        try {
            Invoke-Expression "$Candidate --version" | Out-Null
            $Python = $Candidate
            break
        } catch {}
    }
}

if (-not $Python) {
    throw "No compatible Python executable found. Install Python 3.11 or 3.12 and rerun this script."
}

$Version = Invoke-Expression "$Python -c `"import sys; print(str(sys.version_info.major)+'.'+str(sys.version_info.minor))`""
if (@("3.10", "3.11", "3.12") -notcontains $Version.Trim()) {
    throw "TruthLayer dependencies are pinned for Python 3.10-3.12. Found Python $Version. Install Python 3.11 or 3.12, or pass -Python explicitly."
}

Write-Host "Using Python: $Python"
Write-Host "Creating TruthLayer environment at $VenvPath"
Invoke-Expression "$Python -m venv `"$VenvPath`""

$Pip = Join-Path $VenvPath "Scripts\python.exe"
& $Pip -m pip install --upgrade pip
& $Pip -m pip install -r requirements.txt

Write-Host ""
Write-Host "Environment ready."
Write-Host "Run: .\$VenvPath\Scripts\streamlit.exe run app.py"
