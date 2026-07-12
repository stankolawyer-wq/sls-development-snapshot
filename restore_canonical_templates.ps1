param(
    [string]$ProjectRoot = (Get-Location).Path
)

$ErrorActionPreference = "Stop"

function Find-CanonicalTemplate {
    param(
        [string]$Code,
        [string[]]$FallbackNames
    )

    $candidates = @()

    # Highest priority: exact canonical copies inside migration backups.
    $backupDirs = Get-ChildItem -Path $ProjectRoot -Directory -Filter "document_scenarios_backup_*" -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending

    foreach ($backup in $backupDirs) {
        $exact = Join-Path $backup.FullName "$Code\template.docx"
        if (Test-Path $exact) {
            $candidates += [PSCustomObject]@{
                Path = $exact
                Priority = 1
                Modified = (Get-Item $exact).LastWriteTime
            }
        }

        $nested = Join-Path $backup.FullName "templates\$Code\template.docx"
        if (Test-Path $nested) {
            $candidates += [PSCustomObject]@{
                Path = $nested
                Priority = 2
                Modified = (Get-Item $nested).LastWriteTime
            }
        }
    }

    # Second priority: exact canonical copies in legacy migration archive.
    $legacyDirs = Get-ChildItem -Path $ProjectRoot -Directory -Filter "sls_legacy_scenario_files_*" -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending

    foreach ($legacy in $legacyDirs) {
        $exactMatches = Get-ChildItem -Path $legacy.FullName -Recurse -File -Filter "template.docx" -ErrorAction SilentlyContinue |
            Where-Object { $_.FullName -match [regex]::Escape($Code) }

        foreach ($match in $exactMatches) {
            $candidates += [PSCustomObject]@{
                Path = $match.FullName
                Priority = 3
                Modified = $match.LastWriteTime
            }
        }
    }

    # Final fallback: known historic filenames anywhere in the project.
    foreach ($name in $FallbackNames) {
        $matches = Get-ChildItem -Path $ProjectRoot -Recurse -File -Filter $name -ErrorAction SilentlyContinue |
            Where-Object {
                $_.FullName -notmatch "\\document_scenarios\\$([regex]::Escape($Code))\\template\.docx$"
            }

        foreach ($match in $matches) {
            $candidates += [PSCustomObject]@{
                Path = $match.FullName
                Priority = 4
                Modified = $match.LastWriteTime
            }
        }
    }

    return $candidates |
        Sort-Object Priority, @{Expression="Modified"; Descending=$true} |
        Select-Object -First 1
}

$definitions = @(
    @{
        Code = "advocate_request"
        Names = @("advocate_request_enterprise.docx", "advocate_request_enterprise(1).docx")
    },
    @{
        Code = "civil.statement_absence_hearing"
        Names = @("statement_absence_hearing.docx")
    }
)

Write-Host "SLS canonical DOCX template recovery" -ForegroundColor Cyan
Write-Host "Project root: $ProjectRoot"

foreach ($definition in $definitions) {
    $code = $definition.Code
    $targetDir = Join-Path $ProjectRoot "document_scenarios\$code"
    $target = Join-Path $targetDir "template.docx"

    $source = Find-CanonicalTemplate -Code $code -FallbackNames $definition.Names

    if (-not $source) {
        throw "Не знайдено резервний DOCX для сценарію: $code"
    }

    New-Item -ItemType Directory -Path $targetDir -Force | Out-Null

    if (Test-Path $target) {
        $safetyDir = Join-Path $ProjectRoot "document_scenarios_template_recovery_backup"
        New-Item -ItemType Directory -Path $safetyDir -Force | Out-Null
        $stamp = Get-Date -Format "yyyyMMdd_HHmmss"
        Copy-Item $target (Join-Path $safetyDir "${code}_${stamp}.docx") -Force
    }

    Copy-Item $source.Path $target -Force

    $hash = (Get-FileHash $target -Algorithm SHA256).Hash
    $size = (Get-Item $target).Length

    Write-Host ""
    Write-Host "[RESTORED] $code" -ForegroundColor Green
    Write-Host "Source: $($source.Path)"
    Write-Host "Target: $target"
    Write-Host "Size: $size bytes"
    Write-Host "SHA256: $hash"
}

Write-Host ""
Write-Host "Recovery complete." -ForegroundColor Green
Write-Host "Run:"
Write-Host "  python manage.py check"
Write-Host "  python manage.py check_sls_document_platform --strict"
Write-Host "  python manage.py check_sls_document_engine --strict"
