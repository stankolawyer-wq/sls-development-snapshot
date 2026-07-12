param(
    [string]$ProjectRoot = (Get-Location).Path
)

$ErrorActionPreference = "Stop"

$modelsPath = Join-Path $ProjectRoot "sls_ai_core\models.py"
$adminPath = Join-Path $ProjectRoot "sls_ai_core\admin.py"
$coreUrlsPath = Join-Path $ProjectRoot "sls_ai_core\urls.py"
$toolsPath = Join-Path $ProjectRoot "sls_ai_core\tools\defaults.py"
$workspacePath = Join-Path $ProjectRoot "sls_ai_core\templates\sls_ai_core\workspace.html"
$dashboardPath = Join-Path $ProjectRoot "dashboard\templates\dashboard\home.html"

foreach ($path in @($modelsPath, $adminPath, $coreUrlsPath, $toolsPath, $workspacePath, $dashboardPath)) {
    if (-not (Test-Path $path)) { throw "Не знайдено файл: $path" }
}

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
foreach ($path in @($modelsPath, $adminPath, $coreUrlsPath, $toolsPath, $workspacePath, $dashboardPath)) {
    Copy-Item $path "$path.legal_intelligence_backup_$stamp" -Force
}

function Write-Utf8NoBom([string]$Path, [string]$Content) {
    [System.IO.File]::WriteAllText(
        $Path,
        $Content,
        (New-Object System.Text.UTF8Encoding($false))
    )
}

# Models
$models = Get-Content $modelsPath -Raw -Encoding UTF8
if ($models -notmatch "class AIKnowledgeChunk") {
    $append = Get-Content (Join-Path $ProjectRoot "MODELS_APPEND.py.txt") -Raw -Encoding UTF8
    $models += "`r`n" + $append
    Write-Utf8NoBom $modelsPath $models
}

# Allow AIActionProposal without AIRequest and link legal analysis.
$models = Get-Content $modelsPath -Raw -Encoding UTF8
$models = [regex]::Replace(
    $models,
    '(request\s*=\s*models\.ForeignKey\(\s*AIRequest,\s*on_delete=models\.CASCADE,\s*related_name="action_proposals"\s*,?\s*\))',
    'request = models.ForeignKey(AIRequest, on_delete=models.CASCADE, null=True, blank=True, related_name="action_proposals")',
    1
)
if ($models -notmatch "legal_analysis\s*=\s*models\.ForeignKey") {
    $anchor = 'tool_code = models.CharField(max_length=120)'
    if (-not $models.Contains($anchor)) { throw "Не знайдено AIActionProposal.tool_code anchor." }
    $field = @'
legal_analysis = models.ForeignKey(
        "AILegalAnalysis",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="action_proposals",
    )
    tool_code = models.CharField(max_length=120)
'@
    $models = $models.Replace($anchor, $field)
}
Write-Utf8NoBom $modelsPath $models

# Admin
$admin = Get-Content $adminPath -Raw -Encoding UTF8
if ($admin -notmatch "AIKnowledgeChunkAdmin") {
    $admin += "`r`n" + (Get-Content (Join-Path $ProjectRoot "ADMIN_APPEND.py.txt") -Raw -Encoding UTF8)
    Write-Utf8NoBom $adminPath $admin
}

# Tool
$toolDefaults = Get-Content $toolsPath -Raw -Encoding UTF8
if ($toolDefaults -notmatch "legal.create_task_proposal") {
    $toolDefaults += "`r`n" + (Get-Content (Join-Path $ProjectRoot "TOOLS_APPEND.py.txt") -Raw -Encoding UTF8)
    Write-Utf8NoBom $toolsPath $toolDefaults
}

# Core URLs
$coreUrls = Get-Content $coreUrlsPath -Raw -Encoding UTF8
if ($coreUrls -notmatch "sls_ai_core\.legal_intelligence\.urls") {
    if ($coreUrls -notmatch "from django.urls import include") {
        $coreUrls = $coreUrls.Replace(
            "from django.urls import path",
            "from django.urls import include, path"
        )
    }
    $coreUrls = [regex]::Replace(
        $coreUrls,
        '(urlpatterns\s*=\s*\[)',
        '$1' + "`r`n    path(`"legal/`", include(`"sls_ai_core.legal_intelligence.urls`")),",
        1
    )
    Write-Utf8NoBom $coreUrlsPath $coreUrls
}

# AI Workspace nav
$workspace = Get-Content $workspacePath -Raw -Encoding UTF8
if ($workspace -notmatch 'href="/ai/legal/"') {
    $anchor = '</nav>'
    if (-not $workspace.Contains($anchor)) { throw "Не знайдено </nav> у AI Workspace." }
    $workspace = $workspace.Replace(
        $anchor,
        '    <a href="/ai/legal/">Legal Intelligence</a>' + "`r`n  " + $anchor
    )
    Write-Utf8NoBom $workspacePath $workspace
}

# Dashboard button
$dashboard = Get-Content $dashboardPath -Raw -Encoding UTF8
if ($dashboard -notmatch 'href="/ai/legal/"') {
    $aiPattern = '(?is)(<a\b[^>]*href\s*=\s*["'']/ai/["''][^>]*>.*?</a>)'
    if ([regex]::IsMatch($dashboard, $aiPattern)) {
        $dashboard = [regex]::Replace(
            $dashboard,
            $aiPattern,
            '$1' + "`r`n        <a class=`"ai-legal-link`" href=`"/ai/legal/`">AI Legal</a>",
            1
        )
    } else {
        throw "Не знайдено AI Assistant у Dashboard."
    }
    Write-Utf8NoBom $dashboardPath $dashboard
}

Write-Host "SLS AI Legal Intelligence Enterprise 1.0 installed." -ForegroundColor Green
Write-Host ""
Write-Host "Run:"
Write-Host "  python manage.py check"
Write-Host "  python manage.py migrate sls_ai_core"
Write-Host "  python manage.py seed_sls_ai_knowledge"
Write-Host "  python manage.py test sls_ai_core.tests"
Write-Host "  python manage.py check_sls_ai_legal_intelligence --strict"
