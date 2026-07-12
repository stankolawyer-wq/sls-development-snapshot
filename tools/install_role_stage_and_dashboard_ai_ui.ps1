param(
    [string]$ProjectRoot = (Get-Location).Path
)

$ErrorActionPreference = "Stop"

$dashboardPath = Join-Path $ProjectRoot "dashboard\templates\dashboard\home.html"
$legalDetailPath = Join-Path $ProjectRoot "sls_ai_core\templates\sls_ai_core\legal_analysis_detail.html"

foreach ($path in @($dashboardPath, $legalDetailPath)) {
    if (-not (Test-Path $path)) {
        throw "Не знайдено файл: $path"
    }
}

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
Copy-Item $dashboardPath "$dashboardPath.ai_ui_backup_$stamp" -Force
Copy-Item $legalDetailPath "$legalDetailPath.role_stage_backup_$stamp" -Force

function Write-Utf8NoBom([string]$Path, [string]$Content) {
    [System.IO.File]::WriteAllText(
        $Path,
        $Content,
        (New-Object System.Text.UTF8Encoding($false))
    )
}

$dashboard = Get-Content $dashboardPath -Raw -Encoding UTF8

# Add dedicated stylesheet.
if ($dashboard -notmatch "dashboard_ai_buttons\.css") {
    $styleLink = '<link rel="stylesheet" href="{% static ''sls_ai_core/dashboard_ai_buttons.css'' %}?v=1.0">'
    if ($dashboard -match '(?i)</head>') {
        $dashboard = [regex]::Replace(
            $dashboard,
            '(?i)</head>',
            "  $styleLink`r`n</head>",
            1
        )
    } else {
        throw "Не знайдено </head> у Dashboard."
    }
}

# Remove previous plain AI links; they will be reinserted as one visual group.
$dashboard = [regex]::Replace(
    $dashboard,
    '(?is)\s*<a\b[^>]*href\s*=\s*["'']/ai/["''][^>]*>.*?</a>',
    '',
    1
)
$dashboard = [regex]::Replace(
    $dashboard,
    '(?is)\s*<a\b[^>]*href\s*=\s*["'']/ai/legal/["''][^>]*>.*?</a>',
    '',
    1
)

$aiGroup = @'
<span class="sls-ai-nav-group">
  <a class="sls-ai-nav-button sls-ai-assistant-button" href="/ai/" title="Загальний AI Workspace">
    <span class="sls-ai-nav-icon">✦</span>
    <span class="sls-ai-nav-label">AI Assistant<small>Workspace</small></span>
  </a>
  <a class="sls-ai-nav-button sls-ai-legal-button" href="/ai/legal/" title="Аналіз судових справ">
    <span class="sls-ai-nav-icon">§</span>
    <span class="sls-ai-nav-label">AI Legal<small>Case Intelligence</small></span>
  </a>
</span>
'@

# Preferred insertion after Tasks nav item.
$tasksPattern = '(?is)(<a\b[^>]*href\s*=\s*["'']/tasks/?["''][^>]*>.*?</a>)'
if ([regex]::IsMatch($dashboard, $tasksPattern)) {
    $dashboard = [regex]::Replace(
        $dashboard,
        $tasksPattern,
        '$1' + "`r`n        " + $aiGroup,
        1
    )
} elseif ($dashboard -match '(?i)</nav>') {
    $dashboard = [regex]::Replace(
        $dashboard,
        '(?i)</nav>',
        "        $aiGroup`r`n</nav>",
        1
    )
} else {
    throw "Не знайдено навігацію Dashboard."
}

Write-Utf8NoBom $dashboardPath $dashboard

# Include role/stage component CSS in legal detail.
$legalDetail = Get-Content $legalDetailPath -Raw -Encoding UTF8
if ($legalDetail -notmatch "legal_intelligence_role_stage\.css") {
    $link = '<link rel="stylesheet" href="{% static ''sls_ai_core/legal_intelligence_role_stage.css'' %}?v=1.0">'
    $legalDetail = [regex]::Replace(
        $legalDetail,
        '(?i)</head>',
        "  $link`r`n</head>",
        1
    )
    Write-Utf8NoBom $legalDetailPath $legalDetail
}

Write-Host "Role/Stage and Dashboard AI UI fix installed." -ForegroundColor Green
Write-Host ""
Write-Host "Run:"
Write-Host "  python manage.py check"
Write-Host "  python manage.py test sls_ai_core.tests"
Write-Host "  python manage.py check_sls_ai_legal_intelligence --strict"
Write-Host "  python manage.py runserver"
