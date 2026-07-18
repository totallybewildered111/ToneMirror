# ============================================================
# 语镜 (ToneMirror) 后端启动脚本
# 功能：激活虚拟环境、检查配置、启动 uvicorn 服务
# ============================================================

$ErrorActionPreference = "Stop"
$BackendDir = $PSScriptRoot

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "   语镜 ToneMirror - 后端服务" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# ----------------------------------------------------------
# 1. 激活虚拟环境
# ----------------------------------------------------------
$venvDir = Join-Path $BackendDir "venv"
$activateScript = Join-Path $venvDir "Scripts\Activate.ps1"

if (-not (Test-Path $activateScript)) {
    Write-Host "  错误: 虚拟环境不存在，请先运行 run_all.ps1 或手动创建" -ForegroundColor Red
    Read-Host "按回车键退出"
    exit 1
}

Write-Host "[1/3] 激活虚拟环境..." -ForegroundColor Yellow
& $activateScript
Write-Host "  OK: 虚拟环境已激活" -ForegroundColor Green

# ----------------------------------------------------------
# 2. 检查 .env 配置
# ----------------------------------------------------------
Write-Host "[2/3] 检查配置文件..." -ForegroundColor Yellow
$envFile = Join-Path $BackendDir ".env"
$envExample = Join-Path $BackendDir ".env.example"

if (-not (Test-Path $envFile)) {
    if (Test-Path $envExample) {
        Copy-Item $envExample $envFile
        Write-Host "  已从 .env.example 复制 .env" -ForegroundColor Green
    } else {
        Write-Host "  警告: .env 和 .env.example 均不存在" -ForegroundColor DarkYellow
    }
} else {
    Write-Host "  OK: .env 已存在" -ForegroundColor Green
}

# ----------------------------------------------------------
# 3. 启动 uvicorn
# ----------------------------------------------------------
Write-Host "[3/3] 启动 uvicorn 服务..." -ForegroundColor Yellow
Write-Host ""
Write-Host "  后端地址: http://localhost:8000" -ForegroundColor Magenta
Write-Host "  API 文档: http://localhost:8000/docs" -ForegroundColor Magenta
Write-Host ""

Set-Location $BackendDir
$pythonExe = Join-Path $venvDir "Scripts\python.exe"
& $pythonExe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "后端启动失败，退出代码: $LASTEXITCODE" -ForegroundColor Red
    Write-Host "请保留此窗口中的错误信息。" -ForegroundColor Yellow
    Read-Host "按回车键关闭窗口"
    exit $LASTEXITCODE
}
