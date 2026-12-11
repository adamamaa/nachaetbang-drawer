# 나챗방 서랍 비서 — 시연 영상용 로컬 프록시 서버 (PowerShell 내장 .NET, 추가 설치 불필요)
# 실행 방법:
#   powershell -ExecutionPolicy Bypass -File .\demo-ui\start_demo.ps1
# 주의: API 키는 코드에 저장하지 않고 실행 시 환경변수($env:AGENTBUILDER_API_KEY) 또는 숨김 입력으로만 받습니다.

param(
    [int]$Port = 8787
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$EndpointUrl = "https://nachaetbang-drawer-110edc.agent.be-myagent.ai/agent/v1/run"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $ScriptDir
$IndexPath = Join-Path $ScriptDir "index.html"
$SamplePath = Join-Path $RepoRoot "sample_nachaetbang.txt"
$LocalFontsDir = Join-Path $ScriptDir "fonts"
$FontsDir = if (Test-Path $LocalFontsDir) { $LocalFontsDir } else { Join-Path $RepoRoot "front\public\fonts" }

$ApiKey = $env:AGENTBUILDER_API_KEY
if ([string]::IsNullOrWhiteSpace($ApiKey)) {
    Write-Host ""
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host " 나챗방 서랍 비서 — 시연용 모바일 챗봇 로컬 서버" -ForegroundColor Cyan
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host "빌더 [설정 -> API 키]에서 발급한 x-api-key를 입력하세요 (화면에 보이지 않습니다)." -ForegroundColor Yellow
    $sec = Read-Host -Prompt "AGENTBUILDER_API_KEY" -AsSecureString
    $bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
    try {
        $ApiKey = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)
    } finally {
        [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    }
}

if ([string]::IsNullOrWhiteSpace($ApiKey)) {
    Write-Host "[오류] API 키가 비어 있어 종료합니다." -ForegroundColor Red
    exit 1
}

Add-Type -AssemblyName System.Net.Http
$HttpClient = New-Object System.Net.Http.HttpClient
$HttpClient.Timeout = [TimeSpan]::FromSeconds(240)

$Listener = New-Object System.Net.HttpListener
$Prefix = "http://localhost:$Port/"
$Listener.Prefixes.Add($Prefix)
$Listener.Start()

Write-Host ""
Write-Host "[실행 중] 브라우저에서 아래 주소를 열어 시연 화면을 확인하세요:" -ForegroundColor Green
Write-Host "  $Prefix" -ForegroundColor White
Write-Host "  연결 대상: $EndpointUrl" -ForegroundColor DarkGray
Write-Host "  종료하려면 Ctrl+C 를 누르세요." -ForegroundColor DarkGray
Write-Host ""

function Send-Response {
    param(
        [System.Net.HttpListenerResponse]$Response,
        [int]$StatusCode,
        [string]$ContentType,
        [string]$Body
    )
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($Body)
    $Response.StatusCode = $StatusCode
    $Response.ContentType = "$ContentType; charset=utf-8"
    $Response.ContentLength64 = $bytes.Length
    $Response.OutputStream.Write($bytes, 0, $bytes.Length)
    $Response.OutputStream.Close()
}

function Send-BinaryResponse {
    param(
        [System.Net.HttpListenerResponse]$Response,
        [int]$StatusCode,
        [string]$ContentType,
        [byte[]]$Bytes,
        [string]$CacheControl = "public, max-age=86400"
    )
    $Response.StatusCode = $StatusCode
    $Response.ContentType = $ContentType
    if ($CacheControl) {
        $Response.Headers["Cache-Control"] = $CacheControl
    }
    $Response.ContentLength64 = $Bytes.Length
    $Response.OutputStream.Write($Bytes, 0, $Bytes.Length)
    $Response.OutputStream.Close()
}

try {
    while ($Listener.IsListening) {
        $context = $Listener.GetContext()
        $req = $context.Request
        $res = $context.Response
        $path = $req.Url.AbsolutePath

        try {
            if ($req.HttpMethod -eq "GET" -and ($path -eq "/" -or $path -eq "/index.html")) {
                $html = [System.IO.File]::ReadAllText($IndexPath, [System.Text.Encoding]::UTF8)
                Send-Response -Response $res -StatusCode 200 -ContentType "text/html" -Body $html
            }
            elseif ($req.HttpMethod -eq "GET" -and $path -eq "/api/health") {
                $json = @{ ok = $true; endpoint = $EndpointUrl; has_api_key = $true; runtime = "local-ps1" } | ConvertTo-Json -Compress
                Send-Response -Response $res -StatusCode 200 -ContentType "application/json" -Body $json
            }
            elseif ($req.HttpMethod -eq "GET" -and $path -match "^/fonts/([A-Za-z0-9_-]+\.woff2)$") {
                $fontName = $Matches[1]
                $fontPath = Join-Path $FontsDir $fontName
                if (Test-Path $fontPath) {
                    $fontBytes = [System.IO.File]::ReadAllBytes($fontPath)
                    Send-BinaryResponse -Response $res -StatusCode 200 -ContentType "font/woff2" -Bytes $fontBytes
                } else {
                    Send-Response -Response $res -StatusCode 404 -ContentType "text/plain" -Body "Font Not Found"
                }
            }
            elseif ($req.HttpMethod -eq "GET" -and $path -eq "/api/sample") {
                if (Test-Path $SamplePath) {
                    $txt = [System.IO.File]::ReadAllText($SamplePath, [System.Text.Encoding]::UTF8)
                    $json = @{ ok = $true; filename = "sample_nachaetbang.txt"; content = $txt } | ConvertTo-Json -Compress
                    Send-Response -Response $res -StatusCode 200 -ContentType "application/json" -Body $json
                } else {
                    Send-Response -Response $res -StatusCode 404 -ContentType "application/json" -Body '{"ok":false,"error":"sample_nachaetbang.txt not found"}'
                }
            }
            elseif ($req.HttpMethod -eq "POST" -and $path -eq "/api/run") {
                $reader = New-Object System.IO.StreamReader($req.InputStream, [System.Text.Encoding]::UTF8)
                $rawBody = $reader.ReadToEnd()
                $reader.Close()

                $parsed = $rawBody | ConvertFrom-Json
                $payloadObj = @{
                    input_value = [string]$parsed.input_value
                    input_type  = "chat"
                    output_type = "chat"
                }
                if ($parsed.PSObject.Properties.Name -contains "session_id" -and -not [string]::IsNullOrWhiteSpace($parsed.session_id)) {
                    $payloadObj["session_id"] = [string]$parsed.session_id
                }
                $payloadJson = $payloadObj | ConvertTo-Json -Compress -Depth 6

                $httpReq = New-Object System.Net.Http.HttpRequestMessage([System.Net.Http.HttpMethod]::Post, $EndpointUrl)
                $httpReq.Headers.Add("x-api-key", $ApiKey)
                $httpReq.Content = New-Object System.Net.Http.StringContent($payloadJson, [System.Text.Encoding]::UTF8, "application/json")

                $sw = [System.Diagnostics.Stopwatch]::StartNew()
                $httpRes = $HttpClient.SendAsync($httpReq).GetAwaiter().GetResult()
                $sw.Stop()
                $respText = $httpRes.Content.ReadAsStringAsync().GetAwaiter().GetResult()
                $statusCode = [int]$httpRes.StatusCode

                $answer = ""
                try {
                    $respObj = $respText | ConvertFrom-Json
                    if ($respObj.outputs -and $respObj.outputs[0].outputs -and $respObj.outputs[0].outputs[0].results.message.text) {
                        $answer = [string]$respObj.outputs[0].outputs[0].results.message.text
                    } elseif ($respObj.outputs -and $respObj.outputs[0].outputs -and $respObj.outputs[0].outputs[0].messages -and $respObj.outputs[0].outputs[0].messages[0].message) {
                        $answer = [string]$respObj.outputs[0].outputs[0].messages[0].message
                    } elseif ($respObj.detail) {
                        $answer = [string]$respObj.detail
                    } else {
                        $answer = $respText
                    }
                } catch {
                    $answer = $respText
                }

                $outJson = @{
                    ok          = ($statusCode -ge 200 -and $statusCode -lt 300)
                    status_code = $statusCode
                    elapsed_ms  = $sw.ElapsedMilliseconds
                    endpoint    = $EndpointUrl
                    text        = $answer
                } | ConvertTo-Json -Compress -Depth 6
                Send-Response -Response $res -StatusCode 200 -ContentType "application/json" -Body $outJson
            }
            else {
                Send-Response -Response $res -StatusCode 404 -ContentType "text/plain" -Body "Not Found"
            }
        } catch {
            $errJson = @{ ok = $false; status_code = 500; error = $_.Exception.Message } | ConvertTo-Json -Compress
            Send-Response -Response $res -StatusCode 500 -ContentType "application/json" -Body $errJson
        }
    }
} finally {
    $Listener.Stop()
    $Listener.Close()
    $HttpClient.Dispose()
}
