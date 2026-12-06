param([string]$OutputDirectory)
$ErrorActionPreference='Stop'
$packageDir=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
if(-not $OutputDirectory){$OutputDirectory=Join-Path $packageDir ('results\run_'+[DateTime]::UtcNow.ToString('yyyyMMdd_HHmmss'))}
$docker=(Get-Command docker -ErrorAction Stop).Source
$cpuCount=& $docker info --format '{{.NCPU}}'
if($LASTEXITCODE -ne 0){throw 'Docker Linux engine is unavailable'}
if($cpuCount.Trim() -ne '4'){throw 'Configure the WSL2/Docker backend with exactly four CPUs. See README.'}
$output=[IO.Path]::GetFullPath($OutputDirectory)
New-Item -ItemType Directory -Force -Path $output | Out-Null
$image='wcventure/period@sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc'
& $docker run --rm --privileged -e LC_ALL=C.UTF-8 -e LANG=C.UTF-8 `
  --mount "type=bind,source=$packageDir,target=/package,readonly" `
  --mount "type=bind,source=$output,target=/evidence" `
  $image bash /package/scripts/run_inside.sh
if($LASTEXITCODE -ne 0){throw "Experiment stopped. Partial records are preserved in $output"}
Write-Output "Saved measurement records to $output"
