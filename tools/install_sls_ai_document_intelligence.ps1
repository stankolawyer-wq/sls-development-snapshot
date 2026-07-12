param([string]$ProjectRoot=(Get-Location).Path)
$ErrorActionPreference='Stop'
$settings=Join-Path $ProjectRoot 'crm_lawfirm\settings.py';$dash=Join-Path $ProjectRoot 'dashboard\templates\dashboard\home.html'
if(!(Test-Path $settings)){throw 'settings.py не знайдено'}
$s=Get-Content $settings -Raw -Encoding UTF8
if($s -notmatch '(?m)^\s*MEDIA_ROOT\s*='){$s+="`r`nMEDIA_ROOT = BASE_DIR / 'media'`r`nMEDIA_URL = '/media/'`r`n"}
if($s -notmatch 'SLS_AI_DOCUMENT_MAX_CHARS'){$s+="`r`nSLS_AI_DOCUMENT_MAX_CHARS = 120000`r`nSLS_AI_DOCUMENT_LOW_CONFIDENCE = 0.80`r`nSLS_AI_DOCUMENT_REQUIRE_REVIEW = True`r`n"}
[IO.File]::WriteAllText($settings,$s,(New-Object Text.UTF8Encoding($false)))
Write-Host 'Document Intelligence settings applied.' -ForegroundColor Green
Write-Host 'Run: python manage.py migrate sls_ai_core'
