$ErrorActionPreference = 'Continue'
Set-Location $PSScriptRoot

if (-not (Get-Command node -ErrorAction SilentlyContinue) -or -not (Get-Command npm -ErrorAction SilentlyContinue)) {
    Write-Host 'Node.js no está instalado. Se iniciará el panel interactivo de respaldo incluido.' -ForegroundColor Yellow
} else {
    Push-Location (Join-Path $PSScriptRoot 'frontend')
    try {
        if (-not (Test-Path 'node_modules')) {
            npm ci
            if ($LASTEXITCODE -ne 0) { throw 'npm ci no pudo descargar dependencias.' }
        }
        npm run build
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo compilar el dashboard React.' }
        Write-Host 'Dashboard React compilado correctamente.' -ForegroundColor Green
    } catch {
        Write-Host $_ -ForegroundColor Yellow
        Write-Host 'Se utilizará el dashboard interactivo de respaldo de Python.' -ForegroundColor Yellow
    } finally {
        Pop-Location
    }
}

python (Join-Path $PSScriptRoot 'main.py') panel
