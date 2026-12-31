param([switch]$Force)
$ErrorActionPreference = 'Stop'
$source = Join-Path $PSScriptRoot 'calc-touchstone-import'
$outputDir = Join-Path $PSScriptRoot 'dist'
$output = Join-Path $outputDir 'calc-touchstone-import.oxt'
if ((Test-Path $output) -and -not $Force) { throw "Output already exists: $output. Use -Force to rebuild." }
$files = @(
    'META-INF\manifest.xml',
    'Addons.xcu',
    'CalcWindowState.xcu',
    'description.xml',
    'touchstone_import.py',
    'pythonpath\touchstone_chart.py',
    'pythonpath\touchstone_i18n.py',
    'pythonpath\touchstone_parser.py'
)
$temp = Join-Path ([System.IO.Path]::GetTempPath()) ("touchstone-build-" + [Guid]::NewGuid().ToString('N'))
try {
    $stage = Join-Path $temp 'stage'
    foreach ($relativePath in $files) {
        $stagedPath = Join-Path $stage $relativePath
        $null = New-Item -ItemType Directory -Path (Split-Path -Parent $stagedPath) -Force
        Copy-Item -LiteralPath (Join-Path $source $relativePath) -Destination $stagedPath
    }
    $zip = Join-Path $temp 'calc-touchstone-import.zip'
    Compress-Archive -Path (Join-Path $stage '*') -DestinationPath $zip
    $null = New-Item -ItemType Directory -Path $outputDir -Force
    Move-Item -LiteralPath $zip -Destination $output -Force:$Force
    Write-Host "Created: $output"
}
finally {
    if (Test-Path $temp) { Remove-Item -LiteralPath $temp -Recurse -Force }
}
