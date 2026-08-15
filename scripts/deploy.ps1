param(
  [string]$AppId,
  [switch]$Provision,
  [string]$ConfiguredSpec = 'infra/digitalocean/app.yaml'
)
$ErrorActionPreference = 'Stop'
doctl apps spec validate $ConfiguredSpec --schema-only
if (-not $Provision) {
  Write-Host 'Spec validated. No resources changed. Re-run with -Provision to create/update paid resources.'
  exit 0
}
$specText = Get-Content -LiteralPath $ConfiguredSpec -Raw
if ($specText.Contains('REQUIRED_SET_IN_DIGITALOCEAN')) {
  throw 'Provisioning requires a gitignored configured spec. Copy app.yaml to app.production.yaml, replace every REQUIRED value, then pass -ConfiguredSpec.'
}
if (-not $AppId) {
  $answer = Read-Host 'This can create billable App Platform and PostgreSQL resources. Type PROVISION PAPERCAST'
  if ($answer -cne 'PROVISION PAPERCAST') { throw 'Provisioning cancelled.' }
  doctl apps create --spec $ConfiguredSpec --project-id 399a78ec-ed89-42a8-97db-17d5d205c753 --wait
} else {
  doctl apps update $AppId --spec $ConfiguredSpec --update-sources --wait
}
