$ErrorActionPreference = 'Stop'
$projectDirectory = $PSScriptRoot
$appMarker = 'culvert-sediment-frontend-v1'

function Show-LaunchError([string]$message) {
    Add-Type -AssemblyName PresentationFramework
    [System.Windows.MessageBox]::Show($message, '箱涵前端启动器', 'OK', 'Error') | Out-Null
}

function Test-OurServer([int]$port) {
    try {
        $response = Invoke-WebRequest -Uri "http://127.0.0.1:$port/" -UseBasicParsing -TimeoutSec 2
        return $response.StatusCode -eq 200 -and $response.Content.Contains($appMarker)
    } catch { return $false }
}

function Test-FreePort([int]$port) {
    $listener = $null
    try {
        $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $port)
        $listener.Start()
        return $true
    } catch { return $false }
    finally { if ($listener) { $listener.Stop() } }
}

function Assert-BackendOrigin([int]$port) {
    $origin = "http://127.0.0.1:$port"
    try {
        $response = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/api/v1/health' -Headers @{ Origin = $origin } -UseBasicParsing -TimeoutSec 2
        if ($response.Headers['Access-Control-Allow-Origin'] -eq $origin) { return }
    } catch {}
    throw '已运行的后端未允许当前前端端口访问，请关闭原后端后重新启动。'
}

try {
    if (-not (Test-Path -LiteralPath (Join-Path $projectDirectory 'dist\index.html'))) {
        throw '找不到前端文件 dist\index.html，请保持启动器与 dist 文件夹在同一目录。'
    }
    foreach ($port in 8765..8774) {
        if ((-not (Test-FreePort $port)) -and (Test-OurServer $port)) {
            Start-Process "http://127.0.0.1:$port/"
            exit 0
        }
    }
    $python = Get-Command python.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $python) { throw '未找到 Python。请安装 Python 3，并确保可以在命令行运行 python。' }
    $port = 8765..8774 | Where-Object { Test-FreePort $_ } | Select-Object -First 1
    if (-not $port) { throw '本地端口 8765–8774 均被占用，无法启动前端。' }
    $arguments = @('-m', 'http.server', "$port", '--bind', '127.0.0.1', '--directory', 'dist')
    $server = Start-Process -FilePath $python.Source -ArgumentList $arguments -WorkingDirectory $projectDirectory -WindowStyle Hidden -PassThru
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        Start-Sleep -Milliseconds 250
        if ((-not (Test-FreePort $port)) -and (Test-OurServer $port)) {
            Start-Process "http://127.0.0.1:$port/"
            exit 0
        }
        if ($server.HasExited) { break }
    }
    throw '本地服务未能启动。请确认 Python 3 可运行，并检查安全软件是否阻止了本地服务。'
} catch {
    Show-LaunchError $_.Exception.Message
    exit 1
}


