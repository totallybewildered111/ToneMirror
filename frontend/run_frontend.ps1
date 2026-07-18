# ============================================================
# 语镜 (ToneMirror) 前端启动脚本
# 功能：检查依赖、检查配置、启动 Vite 开发服务器
# ============================================================

$ErrorActionPreference = "Stop"
$FrontendDir = $PSScriptRoot

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "   语镜 ToneMirror - 前端服务" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# ----------------------------------------------------------
# 1. 检查 node_modules
# ----------------------------------------------------------
Write-Host "[1/2] 检查前端依赖..." -ForegroundColor Yellow
$nodeModules = Join-Path $FrontendDir "node_modules"
if (-not (Test-Path $nodeModules)) {
    Write-Host "  node_modules 不存在，正在安装..." -ForegroundColor Yellow
    Set-Location $FrontendDir
    npm install
    Write-Host "  前端依赖安装完成" -ForegroundColor Green
} else {
    Write-Host "  OK: node_modules 已存在" -ForegroundColor Green
}

# ----------------------------------------------------------
# 2. 检查 .env 配置
# ----------------------------------------------------------
Write-Host "[2/2] 检查配置文件..." -ForegroundColor Yellow
$envFile = Join-Path $FrontendDir ".env"
$envExample = Join-Path $FrontendDir ".env.example"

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
# 3. 启动 Vite 开发服务器
# ----------------------------------------------------------
Write-Host ""
Write-Host "  前端地址: http://localhost:5173" -ForegroundColor Magenta
Write-Host ""

Set-Location $FrontendDir
npm run dev
