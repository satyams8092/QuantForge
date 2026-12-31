# Build in the project directory. CXX may point to a portable compiler.
param([string]$Compiler=$env:CXX)
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
    if (!$Compiler) {
        if (Test-Path '.tools\bin\clang++.exe') { $Compiler='.\.tools\bin\clang++.exe' }
        elseif (Get-Command clang++ -ErrorAction SilentlyContinue) { $Compiler='clang++' }
        else { $Compiler='g++' }
    }
    & $Compiler -std=c++20 -Wall -Wextra -O2 -static exchange.cpp -o exchange.next.exe
    if ($LASTEXITCODE) { throw 'Compilation failed' }
    node test.js .\exchange.next.exe
    if ($LASTEXITCODE) { throw 'Parity failure' }
    Move-Item -Force -LiteralPath .\exchange.next.exe -Destination .\exchange.exe
    & .\exchange.exe --bench
} finally { Pop-Location }
