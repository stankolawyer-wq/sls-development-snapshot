param(
    [string]$ProjectRoot = (Get-Location).Path
)

$ErrorActionPreference = "Stop"
$viewsPath = Join-Path $ProjectRoot "sls_ai_core\views.py"
$urlsPath = Join-Path $ProjectRoot "sls_ai_core\urls.py"

foreach ($path in @($viewsPath, $urlsPath)) {
    if (-not (Test-Path $path)) {
        throw "Не знайдено файл: $path"
    }
}

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
Copy-Item $viewsPath "$viewsPath.final_integration_backup_$stamp" -Force
Copy-Item $urlsPath "$urlsPath.final_integration_backup_$stamp" -Force

$views = Get-Content $viewsPath -Raw -Encoding UTF8

if ($views -notmatch "save_ai_document_scenario") {
    $views += @"

# Package 2 Final Integration: canonical atomic save.
from sls_ai_core.document_intelligence.save_views import (
    save_ai_document_scenario,
)
"@
}

$pattern = '(?s)@ai_user_required\s*\r?\n@require_POST\s*\r?\ndef document_intelligence_save\(request,draft_id\):.*?(?=\r?\n@|\z)'
if ([regex]::IsMatch($views, $pattern)) {
    $replacement = @'
@ai_user_required
@require_POST
def document_intelligence_save(request, draft_id):
    return save_ai_document_scenario(request, draft_id)
'@
    $views = [regex]::Replace($views, $pattern, $replacement, 1)
} elseif ($views -notmatch "def document_intelligence_save") {
    $views += @"

@ai_user_required
@require_POST
def document_intelligence_save(request, draft_id):
    return save_ai_document_scenario(request, draft_id)
"@
}

[System.IO.File]::WriteAllText(
    $viewsPath,
    $views,
    (New-Object System.Text.UTF8Encoding($false))
)

Write-Host "Package 2 Final Integration installed." -ForegroundColor Green
Write-Host ""
Write-Host "Run:"
Write-Host "  python manage.py check"
Write-Host "  python manage.py test sls_ai_core.tests"
Write-Host "  python manage.py check_sls_ai_document_intelligence --strict"
Write-Host "  python manage.py repair_sls_ai_document_platform --code civil.claim"
