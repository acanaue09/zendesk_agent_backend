param(
  [string]$Message = "",
  [switch]$NoStage,
  [switch]$NoChecks,
  [switch]$Push
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Fail($msg){ Write-Host "❌ $msg" -ForegroundColor Red; exit 1 }

function Confirm([string]$title,[string]$q,[int]$defaultNo=1){
  $choices = @("&Sim","&Nao")
  return ($Host.UI.PromptForChoice($title,$q,$choices,$defaultNo) -eq 0)
}

# Git disponível?
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Fail "Git nao encontrado no PATH desta sessao." }

# É repo?
try { git rev-parse --is-inside-work-tree | Out-Null } catch { Fail "Nao e um repo Git (sem .git). Entre na pasta do repo." }

# Há mudanças?
$porcelain = git status --porcelain
if (-not $porcelain) { Write-Host "⚠ Nenhuma alteracao para commitar." -ForegroundColor Yellow; exit 0 }

Write-Host "`n📌 Status atual:" -ForegroundColor Cyan
git status

# Stage
if (-not $NoStage) {
  $hasStaged = (git diff --cached --name-only)
  if ($hasStaged) {
    $useStaged = Confirm "Stage" "Ja existem arquivos staged. Usar apenas os staged atuais?" 0
    if (-not $useStaged) { git add . }
  } else {
    git add .
  }
}

$staged = @(git diff --cached --name-only)
if ($staged.Count -eq 0) { Fail "Nada staged para commit." }

# Bloqueio .env
if ($staged -contains ".env") { Fail ".env esta staged. Proibido. Rode: git restore --staged .env" }
if ($staged | Where-Object { $_ -match '^\.env\.' }) { Fail "Arquivo .env.* staged. Proibido." }

# Secret scan (staged diff)
$diff = git diff --cached
$patterns = @(
  "ZENDESK_API_TOKEN\s*=",
  "OTHER_API_TOKEN\s*=",
  "BEGIN\s+PRIVATE\s+KEY",
  "AKIA[0-9A-Z]{16}",
  "-----BEGIN",
  "api[_-]?key\s*=",
  "secret\s*=",
  "token\s*="
)

$hits = @()
foreach ($p in $patterns) { if ($diff -match $p) { $hits += $p } }
if ($hits.Count -gt 0) {
  Write-Host "`n🚨 POSSIVEL SEGREDO NO DIFF STAGED!" -ForegroundColor Red
  ($hits | Sort-Object -Unique) | ForEach-Object { Write-Host " - $_" -ForegroundColor Red }
  if (-not (Confirm "Seguranca" "Continuar MESMO ASSIM? (recomendado: NAO)" 1)) {
    Fail "Commit cancelado para evitar vazamento."
  }
}

# Preview do que vai entrar
Write-Host "`n🧾 Arquivos staged (name-status):" -ForegroundColor Cyan
git diff --cached --name-status

# Mensagem: se não veio, gera heurística
if (-not $Message) {
  $scope = "repo"
  if ($staged | Where-Object { $_ -match 'zendesk' }) { $scope = "zendesk" }
  elseif ($staged | Where-Object { $_ -match 'correlation|services/correlation' }) { $scope = "correlation" }
  elseif ($staged | Where-Object { $_ -match 'cache|core/cache' }) { $scope = "cache" }
  elseif ($staged | Where-Object { $_ -match '^docs/|\.md$' }) { $scope = "docs" }

  $type = "chore"
  if ($staged | Where-Object { $_ -match '^docs/|\.md$' }) { $type = "docs" }
  elseif ($staged | Where-Object { $_ -match '^tests/|test_' }) { $type = "test" }
  elseif ($staged | Where-Object { $_ -match 'refactor' }) { $type = "refactor" }
  elseif ($staged | Where-Object { $_ -match 'fix|bug' }) { $type = "fix" }

  $short = ($staged | Select-Object -First 6) -join ", "
  $Message = "$type($scope): update $short"
}

Write-Host "`n💡 Mensagem proposta:" -ForegroundColor Cyan
Write-Host "  $Message" -ForegroundColor White

# Editar?
if (Confirm "Mensagem" "Deseja editar a mensagem?" 1) {
  $new = Read-Host "Digite a mensagem"
  if ($new) { $Message = $new }
  else { Fail "Mensagem vazia." }
}

# Checks (opcional)
if (-not $NoChecks) {
  if (Confirm "Checks" "Rodar checks antes do commit? (pre-commit/ruff/pytest)" 0) {
    if (Test-Path ".\.venv\Scripts\pre-commit.exe") {
      & .\.venv\Scripts\pre-commit run --all-files
    } else {
      if (Test-Path ".\.venv\Scripts\ruff.exe") { & .\.venv\Scripts\ruff format .; & .\.venv\Scripts\ruff check . }
      if (Test-Path ".\.venv\Scripts\pytest.exe") { & .\.venv\Scripts\pytest -q }
    }
  }
}

# CONFIRMAÇÃO FINAL (obrigatória)
if (-not (Confirm "CONFIRMAR" "Confirmar commit com:`n$Message" 1)) { Fail "Commit cancelado." }

git commit -m $Message
Write-Host "✅ Commit criado." -ForegroundColor Green

# Push opcional, sempre com confirmação
if ($Push -or (Confirm "Push" "Deseja fazer push agora?" 1)) {
  if (Confirm "Push" "Confirmar git push?" 1) {
    git push
    Write-Host "🚀 Push concluido." -ForegroundColor Green
  } else {
    Write-Host "ℹ Push cancelado." -ForegroundColor Yellow
  }
}

Write-Host "`nUso:" -ForegroundColor Cyan
Write-Host "  .\commit-pro.ps1" -ForegroundColor Gray
Write-Host "  .\commit-pro.ps1 -Message ""feat(api): ...""" -ForegroundColor Gray
Write-Host "  .\commit-pro.ps1 -NoChecks" -ForegroundColor Gray
Write-Host "  .\commit-pro.ps1 -Push" -ForegroundColor Gray
