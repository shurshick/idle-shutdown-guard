param(
  [string]$RepoName = "idle-shutdown-guard",
  [string]$Version = "0.2.3",
  [string]$Tag = "v$Version-3"
)

$ErrorActionPreference = "Stop"

if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
  throw "GitHub CLI 'gh' is not installed or is not in PATH."
}

$repoPath = (Resolve-Path -LiteralPath $PSScriptRoot).Path
Set-Location -LiteralPath $repoPath

$spec = Get-Content -Raw packaging/idle-shutdown-guard.spec
if ($spec -notmatch '(?m)^Release:\s+(\d+)' -or $Tag -ne "v$Version-$($Matches[1])") {
  throw "Expected tag vX.Y.Z-N matching the RPM spec."
}
if ($spec -notmatch "(?m)^Version:\s+$([regex]::Escape($Version))\s*$") {
  throw "Version does not match RPM spec."
}
$changes = git status --porcelain
if ($LASTEXITCODE -ne 0 -or $changes) { throw "Commit your changes first." }
$branch = git branch --show-current
if ($branch -ne "main") { throw "Run from main." }

gh auth status
if ($LASTEXITCODE -ne 0) {
  throw "GitHub CLI is not authenticated. Run: gh auth login -h github.com"
}

$tags = @(git tag --list $Tag)
if ($LASTEXITCODE -ne 0) { throw "Could not list tags." }
if ($tags -contains $Tag) {
  $target = git rev-list -1 $Tag
  $head = git rev-parse HEAD
  if ($target -ne $head) { throw "Tag already points to a different commit. Do not overwrite it." }
} else {
  git tag -a $Tag -m "Release $Tag"
  if ($LASTEXITCODE -ne 0) { throw "Could not create tag." }
}
$remotes = @(git remote)
if ($remotes -notcontains "origin") {
  gh repo create $RepoName --private --source . --remote origin
  if ($LASTEXITCODE -ne 0) { throw "Could not create repository." }
}
git push --atomic -u origin main "refs/tags/$Tag"
if ($LASTEXITCODE -ne 0) { throw "Push failed." }
Write-Host "GitHub Actions publishes packages on new tags. Check the Release packages workflow."
