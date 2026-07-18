# ============================================================
# 语镜 (ToneMirror) 一键启动脚本
# 功能：检查环境、安装依赖、启动前后端服务
# ============================================================

$ErrorActionPreference = "Stop"
$ProjectRoot = $PSScriptRoot
$BackendDir = Join-Path $ProjectRoot "backend"
$FrontendDir = Join-Path $ProjectRoot "frontend"

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "   语镜 ToneMirror - 一键启动" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# ----------------------------------------------------------
# 1. 检查 Python
# ----------------------------------------------------------
Write-Host "[1/6] 检查 Python 环境..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "  OK: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "  错误: 未找到 Python，请先安装 Python 3.12+" -ForegroundColor Red
    Write-Host "  下载地址: https://www.python.org/downloads/" -ForegroundColor Red
    Read-Host "按回车键退出"
    exit 1
}

# ----------------------------------------------------------
# 2. 检查 Node.js
# ----------------------------------------------------------
Write-Host "[2/6] 检查 Node.js 环境..." -ForegroundColor Yellow
try {
    $nodeVersion = node --version 2>&1
    Write-Host "  OK: Node.js $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "  错误: 未找到 Node.js，请先安装 Node.js 18+" -ForegroundColor Red
    Write-Host "  下载地址: https://nodejs.org/" -ForegroundColor Red
    Read-Host "按回车键退出"
    exit 1
}

# ----------------------------------------------------------
# 3. 后端虚拟环境
# ----------------------------------------------------------
Write-Host "[3/6] 检查后端虚拟环境..." -ForegroundColor Yellow
$venvDir = Join-Path $BackendDir "venv"
if (-not (Test-Path $venvDir)) {
    Write-Host "  虚拟环境不存在，正在创建..." -ForegroundColor Yellow
    python -m venv $venvDir
    Write-Host "  虚拟环境创建完成" -ForegroundColor Green
} else {
    Write-Host "  OK: 虚拟环境已存在" -ForegroundColor Green
}

# ----------------------------------------------------------
# 4. 后端依赖安装
# ----------------------------------------------------------
Write-Host "[4/6] 检查后端依赖..." -ForegroundColor Yellow
$activateScript = Join-Path $venvDir "Scripts\Activate.ps1"
& $activateScript

$pipList = pip list 2>&1
if ($pipList -match "fastapi" -and $pipList -match "uvicorn") {
    Write-Host "  OK: 后端依赖已安装" -ForegroundColor Green
} else {
    Write-Host "  正在安装后端依赖..." -ForegroundColor Yellow
    $requirementsFile = Join-Path $BackendDir "requirements.txt"
    pip install -r $requirementsFile --quiet
    Write-Host "  后端依赖安装完成" -ForegroundColor Green
}

deactivate

# ----------------------------------------------------------
# 5. 前端依赖安装
# ----------------------------------------------------------
Write-Host "[5/6] 检查前端依赖..." -ForegroundColor Yellow
$nodeModules = Join-Path $FrontendDir "node_modules"
if (-not (Test-Path $nodeModules)) {
    Write-Host "  node_modules 不存在，正在安装..." -ForegroundColor Yellow
    Push-Location $FrontendDir
    npm install --silent
    Pop-Location
    Write-Host "  前端依赖安装完成" -ForegroundColor Green
} else {
    Write-Host "  OK: node_modules 已存在" -ForegroundColor Green
}

# ----------------------------------------------------------
# 6. 检查 .env 配置文件
# ----------------------------------------------------------
Write-Host "[6/6] 检查配置文件..." -ForegroundColor Yellow

$backendEnv = Join-Path $BackendDir ".env"
$backendEnvExample = Join-Path $BackendDir ".env.example"
if (-not (Test-Path $backendEnv)) {
    if (Test-Path $backendEnvExample) {
        Copy-Item $backendEnvExample $backendEnv
        Write-Host "  后端: 已从 .env.example 复制 .env" -ForegroundColor Green
    }
} else {
    Write-Host "  后端: .env 已存在" -ForegroundColor Green
}

$frontendEnv = Join-Path $FrontendDir ".env"
$frontendEnvExample = Join-Path $FrontendDir ".env.example"
if (-not (Test-Path $frontendEnv)) {
    if (Test-Path $frontendEnvExample) {
        Copy-Item $frontendEnvExample $frontendEnv
        Write-Host "  前端: 已从 .env.example 复制 .env" -ForegroundColor Green
    }
} else {
    Write-Host "  前端: .env 已存在" -ForegroundColor Green
}

# ----------------------------------------------------------
# 启动后端服务（新窗口）
# ----------------------------------------------------------
Write-Host ""
Write-Host "正在启动后端服务..." -ForegroundColor Yellow
$backendScript = Join-Path $BackendDir "run_backend.ps1"
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$backendScript`"" `
    -WorkingDirectory $BackendDir -WindowStyle Normal

# 后端必须通过健康检查后才启动前端。Vite 在后端未运行时会把代理失败显示为 HTTP 500。
Write-Host "等待后端健康检查..." -ForegroundColor Yellow
$backendReady = $false
for ($attempt = 1; $attempt -le 20; $attempt++) {
    Start-Sleep -Seconds 1
    try {
        $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health" -TimeoutSec 2
        if ($health.status -eq "ok") {
            $backendReady = $true
            break
        }
    } catch {
        # 后端仍在启动；继续等待。
    }
}

if (-not $backendReady) {
    Write-Host ""
    Write-Host "错误: 后端未能在 20 秒内启动，前端不会启动。" -ForegroundColor Red
    Write-Host "请查看刚打开的“语镜 ToneMirror - 后端服务”窗口中的具体错误。" -ForegroundColor Yellow
    Read-Host "按回车键退出"
    exit 1
}
Write-Host "  OK: 后端健康检查通过" -ForegroundColor Green

# ----------------------------------------------------------
# 启动前端服务（新窗口）
# ----------------------------------------------------------
Write-Host "正在启动前端服务..." -ForegroundColor Yellow
$frontendScript = Join-Path $FrontendDir "run_frontend.ps1"
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$frontendScript`"" `
    -WorkingDirectory $FrontendDir -WindowStyle Normal

# ----------------------------------------------------------
# 打印访问地址
# ----------------------------------------------------------
Start-Sleep -Seconds 1

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "   语镜 ToneMirror 启动成功!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  前端地址:   " -NoNewline; Write-Host "http://localhost:5173" -ForegroundColor Magenta
Write-Host "  后端地址:   " -NoNewline; Write-Host "http://localhost:8000" -ForegroundColor Magenta
Write-Host "  API 文档:   " -NoNewline; Write-Host "http://localhost:8000/docs" -ForegroundColor Magenta
Write-Host ""
Write-Host "  提示: 关闭两个 PowerShell 窗口即可停止服务" -ForegroundColor DarkGray
Write-Host ""
