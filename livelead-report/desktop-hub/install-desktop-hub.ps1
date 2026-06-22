# Desktop hub installer (ASCII filenames — no mojibake on Windows)
param(
    [string]$Hub = "$env:USERPROFILE\Desktop\LiveLead-Report",
    [string]$Project = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path,
    [string]$Month = "2026-06",
    [string]$GoogleSheetId = "1nXwGxFBNsAtJuTbX6y8cw6kYFwICb5uLfLar7H5bato",
    [string]$SurgeUrl = "https://ll-report-202605.surge.sh",
    [string]$GoogleCredentials = ""
)

$ErrorActionPreference = "Stop"
$Hub = [System.IO.Path]::GetFullPath($Hub)
$CsvDir = Join-Path $Hub "csv"
$ReportDir = Join-Path $Hub "reports"
$GoogleUrl = "https://docs.google.com/spreadsheets/d/$GoogleSheetId/edit"
$TemplateDir = Join-Path $PSScriptRoot "templates"
$Utf8Bom = New-Object System.Text.UTF8Encoding $true
$Utf8NoBom = New-Object System.Text.UTF8Encoding $false

New-Item -ItemType Directory -Force -Path $Hub, $CsvDir, $ReportDir | Out-Null

# Remove old garbled bat/shortcuts if re-installing same parent folder
$legacyNames = @(
    "1-下書き.bat", "2-生成.bat", "3-報告書を開く.bat",
    "入力シート.url", "公開サイト.url", "使い方.txt"
)
foreach ($name in $legacyNames) {
    $p = Join-Path $Hub $name
    if (Test-Path $p) { Remove-Item $p -Force }
}

$hubIni = @"
[paths]
project=$Project
hub=$Hub

[defaults]
month=$Month

[urls]
google_sheet=$GoogleUrl
surge=$SurgeUrl

[google]
sheet_id=$GoogleSheetId
credentials=$GoogleCredentials

[workflow]
source=google
auto_narrative=true
"@
[System.IO.File]::WriteAllText((Join-Path $Hub "hub-config.ini"), $hubIni, $Utf8NoBom)

function Write-UrlShortcut($Path, $Url) {
    [System.IO.File]::WriteAllText($Path, "[InternetShortcut]`r`nURL=$Url`r`n")
}

Write-UrlShortcut (Join-Path $Hub "input-sheet.url") $GoogleUrl
Write-UrlShortcut (Join-Path $Hub "publish-site.url") $SurgeUrl

Get-ChildItem $TemplateDir -Filter "*.bat" | ForEach-Object {
    $text = [System.IO.File]::ReadAllText($_.FullName, [System.Text.Encoding]::UTF8)
    $text = $text.Replace("__PROJECT__", $Project)
    [System.IO.File]::WriteAllText((Join-Path $Hub $_.Name), $text, $Utf8Bom)
}

$readme = @"
LiveLead Monthly Report — Desktop folder

1. input-sheet.url     Open Google Sheet (enter numbers in 月次入力)
2. 2-generate.bat      Build HTML (Google + hybrid AI narrative)
3. 3-open.bat          Open report, edit text, save narrative-edits.json
4. 5-save.bat          Push edits to Google Sheet + history
5. 4-deploy.bat        Publish to surge (URL auto-recorded)

Month: 2-generate.bat 2026-06

Folders:
  csv\                 Backup CSV (auto-updated on generate/save)
  reports\             HTML per month + publish.url + narrative-edits.json
  published-urls.csv   All surge URLs by month

Setup Google API:
  hub-config.ini [google] credentials= path to service-account.json
  Share spreadsheet with service account email (Editor)

Details: livelead-report\desktop-hub\README.md
"@
[System.IO.File]::WriteAllText((Join-Path $Hub "README.txt"), $readme, $Utf8Bom)

# Copy CSV from data/current or legacy csv folder
$SrcData = Join-Path $Project "data\current"
if (Test-Path $SrcData) {
    Get-ChildItem $SrcData -Filter "*.csv" | ForEach-Object {
        Copy-Item $_.FullName (Join-Path $CsvDir $_.Name) -Force
    }
}

# Migrate from old hub folder on Desktop (Japanese name)
$Desktop = [System.IO.Path]::Combine($env:USERPROFILE, "Desktop")
Get-ChildItem $Desktop -Directory | ForEach-Object {
    if ((Test-Path (Join-Path $_.FullName "hub-config.ini")) -and ($_.FullName -ne $Hub)) {
        $oldCsv = Join-Path $_.FullName "csv"
        if (Test-Path $oldCsv) {
            Get-ChildItem $oldCsv -Filter "*.csv" | ForEach-Object {
                Copy-Item $_.FullName (Join-Path $CsvDir $_.Name) -Force
            }
            Write-Host "Migrated CSV from: $($_.FullName)"
        }
    }
}

Write-Host "Installed: $Hub"
Write-Host "  1-draft.bat / 2-generate.bat / 3-open.bat / 4-deploy.bat / 5-save.bat"
Write-Host "  input-sheet.url / publish-site.url"

Push-Location $Project
$py = Join-Path $Project ".venv\Scripts\python.exe"
if (Test-Path $py) {
    & $py (Join-Path $PSScriptRoot "verify-hub.py") --month $Month --hub $Hub --skip-draft
}
Pop-Location
