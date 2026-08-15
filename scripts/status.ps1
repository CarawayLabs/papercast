param([Parameter(Mandatory=$true)][string]$AppId)
$ErrorActionPreference = 'Stop'
doctl apps get $AppId
doctl apps list-deployments $AppId --format ID,Phase,Created,Updated,Cause

