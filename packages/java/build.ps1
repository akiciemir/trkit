# Builds and verifies the Java port with plain javac/java (no Maven needed).
#   powershell -File build.ps1      (Windows PowerShell 5.1)
#   pwsh -File build.ps1            (PowerShell 7, any OS)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$out = Join-Path $PSScriptRoot 'build'
$main = Join-Path $out 'main'
$test = Join-Path $out 'test'
$cp = $main + [IO.Path]::PathSeparator + $test

function Invoke-Step([string]$exe, [string[]]$argv) {
    & $exe @argv
    if ($LASTEXITCODE -ne 0) { throw "$exe $($argv -join ' ') exited $LASTEXITCODE" }
}

if (Test-Path $out) { Remove-Item -Recurse -Force $out }

$sources = Get-ChildItem -Recurse -Filter *.java (Join-Path $PSScriptRoot 'src/main/java') | ForEach-Object { $_.FullName }
Invoke-Step javac (@('--release', '17', '-encoding', 'UTF-8', '-Xlint:all', '-Werror', '-d', $main) + $sources)

$res = Join-Path $main 'io/github/akiciemir/trkit/data'
New-Item -ItemType Directory -Force $res | Out-Null
Copy-Item (Join-Path $PSScriptRoot 'data/json/*.json') $res
Copy-Item (Join-Path $PSScriptRoot 'data/MANIFEST.json') $res

Invoke-Step java @('--module-path', $main, '--describe-module', 'io.github.akiciemir.trkit')

$extra = @((Join-Path $PSScriptRoot 'conformance/ConformanceMain.java'), (Join-Path $PSScriptRoot 'tests/SelfTest.java'))
Invoke-Step javac (@('--release', '17', '-encoding', 'UTF-8', '-Xlint:all', '-cp', $main, '-d', $test) + $extra)

Invoke-Step java @('-cp', $cp, 'io.github.akiciemir.trkit.SelfTest', 'data')
Invoke-Step java @('-cp', $cp, 'io.github.akiciemir.trkit.ConformanceMain', '--data', 'data')
Invoke-Step java @('-cp', $cp, 'io.github.akiciemir.trkit.ConformanceMain', '--data', (Join-Path $PSScriptRoot '../../data'), '--quiet')
Write-Output 'build.ps1: all steps passed'
