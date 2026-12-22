# Build cvconv.exe (work/video), the command line around the installer's movie code; needed by tools/game/movies.py.
# Uses only the .NET Framework 4 C# compiler that ships with Windows.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$csc  = Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
if (-not (Test-Path $csc)) { $csc = Join-Path $env:WINDIR 'Microsoft.NET/Framework/v4.0.30319/csc.exe' }
$out = Join-Path $root 'work/video'
New-Item -ItemType Directory -Force $out | Out-Null
$src  = 'cvconv.cs','Complete.cs' | ForEach-Object { Join-Path $PSScriptRoot $_ }
$src += 'Cinepak.cs','CinepakEnc.cs','AviIO.cs','MovieConvert.cs','MovieEdits.cs' | ForEach-Object { Join-Path (Join-Path $root 'installer') $_ }

& $csc /nologo /optimize /warnaserror+ "/out:$(Join-Path $out 'cvconv.exe')" @src
if ($LASTEXITCODE) { throw 'cvconv build failed' }
