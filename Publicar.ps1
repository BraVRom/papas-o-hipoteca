# Publishes a new public repository only; never overwrites an existing repository.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Invoke-Checked {
    param([string]$Command, [string[]]$Arguments)
    $previousPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & $Command @Arguments
        $exitCode = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $previousPreference
    }
    if ($exitCode -ne 0) { throw "$Command failed (exit $exitCode)." }
}
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) { throw 'Install GitHub CLI: winget install --id GitHub.cli -e. Reopen PowerShell.' }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'Install Git: winget install --id Git.Git -e. Reopen PowerShell.' }
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { throw 'Install Python 3 before publishing; the public-release safety check must run first.' }
Invoke-Checked python @('scripts/check_public_release.py')
& gh auth status --hostname github.com
if ($LASTEXITCODE -ne 0) { Invoke-Checked gh @('auth','login','--hostname','github.com','--git-protocol','https','--web') }
$login = & gh api user --jq .login
if ($LASTEXITCODE -ne 0 -or $login -ine 'BraVRom') { throw 'Wrong account. Authenticate as BraVRom first.' }
$repo = 'BraVRom/papas-o-hipoteca'
if (Test-Path .git) { throw 'Already a Git working tree. Use the README recovery steps instead of rerunning.' }
$previousPreference = $ErrorActionPreference
try {
    $ErrorActionPreference = 'Continue'
    & gh repo view $repo --json nameWithOwner 2>$null | Out-Null
    $repoExists = $LASTEXITCODE -eq 0
} finally {
    $ErrorActionPreference = $previousPreference
}
if ($repoExists) { throw 'Repository already exists. No files have been overwritten.' }
Invoke-Checked gh @('auth','setup-git')
Invoke-Checked git @('init','-b','main')
# Local-only identity; does not change global Git settings.
$uid = & gh api user --jq .id
if ($LASTEXITCODE -ne 0) { throw 'Unable to read account ID.' }
Invoke-Checked git @('config','user.name',$login)
Invoke-Checked git @('config','user.email',"$uid+$login@users.noreply.github.com")
Invoke-Checked git @('add','--all')
Invoke-Checked git @('commit','-m','Initial public release: Papas o Hipoteca v0.4')
Invoke-Checked gh @('repo','create',$repo,'--public','--source=.','--remote=origin','--description','Observatorio abierto de precios de alimentacion en Canarias')
# Push the main branch before configuring Pages.
Invoke-Checked git @('push','-u','origin','main')
Invoke-Checked gh @('api','--method','POST',"repos/$repo/pages",'-f','build_type=workflow')
# Explicit dispatch also covers the case where initial push occurred before Pages was enabled.
Invoke-Checked gh @('workflow','run','pages.yml','--repo',$repo,'--ref','main')
Write-Host "Repository: https://github.com/$repo"
Write-Host 'Expected URL after a successful deployment: https://bravrom.github.io/papas-o-hipoteca/'
Write-Host "Check deployment: gh run list --repo $repo --workflow pages.yml"
