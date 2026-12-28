$ErrorActionPreference = 'Stop'
if (Get-Command py -ErrorAction SilentlyContinue) { $runner = 'py' } else { $runner = 'python' }
& $runner "$PSScriptRoot/../install.py" @args
exit $LASTEXITCODE
