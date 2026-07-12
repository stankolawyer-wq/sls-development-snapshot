param(
    [string]$ProjectRoot = (Get-Location).Path
)

$ErrorActionPreference = "Stop"
$templatePath = Join-Path $ProjectRoot "dashboard\templates\dashboard\home.html"
$clockPath = Join-Path $ProjectRoot "static\sls\js\sls-dashboard.js"

if (-not (Test-Path $templatePath)) {
    throw "Не знайдено Dashboard template: $templatePath"
}

$content = Get-Content $templatePath -Raw -Encoding UTF8

function Replace-Required {
    param([string]$Old, [string]$New)
    if ($script:content.Contains($New)) {
        return
    }
    if (-not $script:content.Contains($Old)) {
        throw "Не знайдено очікуваний фрагмент у home.html: $Old"
    }
    $script:content = $script:content.Replace($Old, $New)
}

Replace-Required "{% load static %}" "{% load static sls_format %}"

Replace-Required "{{ total_charged }} грн" "{{ total_charged|sls_money }}"
Replace-Required "{{ total_paid }} грн" "{{ total_paid|sls_money }}"
Replace-Required "{{ total_debt }} грн" "{{ total_debt|sls_money }}"
Replace-Required "{{ paid_today }} грн" "{{ paid_today|sls_money }}"
Replace-Required "{{ paid_month }} грн" "{{ paid_month|sls_money }}"
Replace-Required "{{ total_expected }} грн" "{{ total_expected|sls_money }}"
Replace-Required "{{ court_fees_month }} грн" "{{ court_fees_month|sls_money }}"
Replace-Required "{{ finance_paid_pct }}%" "{{ finance_paid_pct|sls_percent }}"
Replace-Required "{{ finance_debt_pct }}%" "{{ finance_debt_pct|sls_percent }}"

Replace-Required "{{ hearing.hearing_date }}" "{{ hearing.hearing_date|sls_date }}"
Replace-Required '{{ hearing.hearing_time|time:"H:i" }}' "{{ hearing.hearing_time|sls_time }}"
Replace-Required '{{ event.event_time|time:"H:i" }}' "{{ event.event_time|sls_time }}"
Replace-Required "{{ event.event_date }}" "{{ event.event_date|sls_date }}"
Replace-Required "{{ payment.payment_date }}" "{{ payment.payment_date|sls_date }}"
Replace-Required "{{ task.deadline }}" "{{ task.deadline|sls_date }}"

Replace-Required "{{ payment.amount }} грн" "{{ payment.amount|sls_money }}"
Replace-Required "{{ row.paid }} грн" "{{ row.paid|sls_money }}"
Replace-Required "{{ row.amount }} грн" "{{ row.amount|sls_money }}"

Set-Content -Path $templatePath -Value $content -Encoding UTF8

if (Test-Path $clockPath) {
    $clock = Get-Content $clockPath -Raw -Encoding UTF8
    $old = "now.toLocaleTimeString('uk-UA',{hour:'2-digit',minute:'2-digit'})"
    $new = "now.toLocaleTimeString('uk-UA',{hour:'2-digit',minute:'2-digit',hour12:false})"
    if ($clock.Contains($old)) {
        $clock = $clock.Replace($old, $new)
        Set-Content -Path $clockPath -Value $clock -Encoding UTF8
    }
}

Write-Host "Sprint 5.5E Enterprise Formatting applied." -ForegroundColor Green
Write-Host "Updated: $templatePath"
if (Test-Path $clockPath) { Write-Host "Updated: $clockPath" }
