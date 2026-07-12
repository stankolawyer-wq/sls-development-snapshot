param(
    [string]$ProjectRoot = (Get-Location).Path
)

$ErrorActionPreference = "Stop"

$settingsPath = Join-Path $ProjectRoot "crm_lawfirm\settings.py"
$urlsPath = Join-Path $ProjectRoot "crm_lawfirm\urls.py"
$dashboardPath = Join-Path $ProjectRoot "dashboard\templates\dashboard\home.html"

foreach ($path in @($settingsPath, $urlsPath, $dashboardPath)) {
    if (-not (Test-Path $path)) {
        throw "Не знайдено файл: $path"
    }
}

function Backup-File([string]$Path) {
    $stamp = Get-Date -Format "yyyyMMdd_HHmmss"
    Copy-Item $Path "$Path.ai_core_backup_$stamp" -Force
}

Backup-File $settingsPath
Backup-File $urlsPath
Backup-File $dashboardPath

$settings = Get-Content $settingsPath -Raw -Encoding UTF8
if ($settings -notmatch "sls_ai_core\.apps\.SlsAiCoreConfig") {
    $anchor = "'legal_services',"
    if (-not $settings.Contains($anchor)) {
        throw "Не знайдено anchor INSTALLED_APPS: $anchor"
    }
    $settings = $settings.Replace(
        $anchor,
        "$anchor`r`n    'sls_ai_core.apps.SlsAiCoreConfig',"
    )
}
if ($settings -notmatch "SLS_AI_DEFAULT_PROVIDER") {
    $settings += @"

# SLS AI Core Enterprise Foundation
SLS_AI_DEFAULT_PROVIDER = "mock"
SLS_AI_USE_PERMISSION = "sls_ai_core.use_ai_core"
SLS_AI_EXTERNAL_TRANSFER_DEFAULT = False
SLS_AI_RETENTION_DAYS = 90
"@
}
Set-Content $settingsPath $settings -Encoding UTF8

$urls = Get-Content $urlsPath -Raw -Encoding UTF8
if ($urls -notmatch 'path\("ai/"') {
    $anchor = 'path("file-platform/", include("sls_file_platform.urls")),'
    if (-not $urls.Contains($anchor)) {
        throw "Не знайдено URL anchor: $anchor"
    }
    $urls = $urls.Replace(
        $anchor,
        "$anchor`r`n    path(`"ai/`", include(`"sls_ai_core.urls`")),"
    )
}
Set-Content $urlsPath $urls -Encoding UTF8

$dashboard = Get-Content $dashboardPath -Raw -Encoding UTF8
if ($dashboard -notmatch 'href="/ai/"') {
    $navAnchor = '<a href="/tasks/">✅ Завдання</a>'
    if ($dashboard.Contains($navAnchor)) {
        $dashboard = $dashboard.Replace(
            $navAnchor,
            "$navAnchor <a href=`"/ai/`">AI Assistant</a>"
        )
    } else {
        # Safe fallback: add to first navigation block before search form.
        $searchAnchor = '<form class="sls-top-search"'
        if (-not $dashboard.Contains($searchAnchor)) {
            throw "Не знайдено місце для AI Assistant у Dashboard."
        }
        $dashboard = $dashboard.Replace(
            $searchAnchor,
            '<a href="/ai/">AI Assistant</a>' + "`r`n" + $searchAnchor
        )
    }
}
Set-Content $dashboardPath $dashboard -Encoding UTF8

Write-Host "SLS AI Core Foundation integration applied." -ForegroundColor Green
Write-Host "Backups created next to settings.py, urls.py and dashboard/home.html."
Write-Host ""
Write-Host "Run:"
Write-Host "  python manage.py check"
Write-Host "  python manage.py migrate sls_ai_core"
Write-Host "  python manage.py test sls_ai_core.tests"
Write-Host "  python manage.py check_sls_ai_core --strict"
