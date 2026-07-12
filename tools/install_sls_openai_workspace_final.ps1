param(
    [string]$ProjectRoot = (Get-Location).Path
)

$ErrorActionPreference = "Stop"

$providersInit = Join-Path $ProjectRoot "sls_ai_core\providers\__init__.py"
$defaultsPath = Join-Path $ProjectRoot "sls_ai_core\instructions\defaults.py"
$urlsPath = Join-Path $ProjectRoot "sls_ai_core\urls.py"

foreach ($path in @($providersInit, $defaultsPath, $urlsPath)) {
    if (-not (Test-Path $path)) {
        throw "Не знайдено файл: $path"
    }
}

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
foreach ($path in @($providersInit, $defaultsPath, $urlsPath)) {
    Copy-Item $path "$path.openai_workspace_backup_$stamp" -Force
}

function Write-Utf8NoBom([string]$Path, [string]$Content) {
    [System.IO.File]::WriteAllText(
        $Path,
        $Content,
        (New-Object System.Text.UTF8Encoding($false))
    )
}

# Provider registration
$providers = Get-Content $providersInit -Raw -Encoding UTF8
if ($providers -notmatch "openai_provider") {
    $providers += "`r`nfrom . import openai_provider  # noqa: F401`r`n"
    Write-Utf8NoBom $providersInit $providers
}

# Workspace instruction registration
$defaults = Get-Content $defaultsPath -Raw -Encoding UTF8
if ($defaults -notmatch "register_workspace_final_instruction") {
    $defaults += @"

from .workspace_final import register_workspace_final_instruction
register_workspace_final_instruction()
"@
    Write-Utf8NoBom $defaultsPath $defaults
}

# Final routes: keep old non-workspace endpoints, replace only workspace/run.
$urls = Get-Content $urlsPath -Raw -Encoding UTF8
if ($urls -notmatch "workspace_final import views as final_workspace_views") {
    $urls = $urls.Replace(
        "from . import views",
        "from . import views`r`nfrom .workspace_final import views as final_workspace_views"
    )
}

$urls = [regex]::Replace(
    $urls,
    'path\(""\s*,\s*views\.workspace\s*,\s*name="workspace"\s*\)',
    'path("", final_workspace_views.workspace, name="workspace")',
    1
)
$urls = [regex]::Replace(
    $urls,
    'path\("api/run/"\s*,\s*views\.api_run\s*,\s*name="api_run"\s*\)',
    'path("api/run/", final_workspace_views.api_run, name="api_run")',
    1
)

if ($urls -notmatch 'name="api_context_search"') {
    $anchor = 'urlpatterns = ['
    $insertion = @'
urlpatterns = [
    path("api/context-search/", final_workspace_views.api_context_search, name="api_context_search"),
    path("api/sessions/<uuid:session_id>/", final_workspace_views.api_session, name="api_session"),
    path("api/provider-health/", final_workspace_views.api_provider_health, name="api_provider_health"),
'@
    $urls = $urls.Replace($anchor, $insertion)
}

Write-Utf8NoBom $urlsPath $urls

Write-Host "SLS OpenAI Provider + Final Workspace installed." -ForegroundColor Green
Write-Host ""
Write-Host "Next:"
Write-Host "  setx OPENAI_API_KEY `"your-key`""
Write-Host "  setx SLS_OPENAI_MODEL `"your-available-model`""
Write-Host "  Close and reopen PowerShell."
Write-Host "  python manage.py configure_sls_openai --model `"your-available-model`" --default --live-check"
Write-Host "  python manage.py check"
Write-Host "  python manage.py test sls_ai_core.tests"
Write-Host "  python manage.py check_sls_ai_platform --strict --live-openai"
