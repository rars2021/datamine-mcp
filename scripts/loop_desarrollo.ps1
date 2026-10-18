# Loop de desarrollo del MCP de Datamine con Claude Code sin interfaz (claude -p).
# Cada ciclo: el planificador (Opus) elige una unidad del mapa o de FLUJO.md y delega en los subagentes de
# .claude\agents (cortas: consulta y verificador Haiku; largas: investigador Fable, desglosador Sonnet; ejecutor Sonnet),
# verifica y hace commit. Trabaja en una rama nueva; no hace push; no abre Studio RM.
# Para cortarlo con calma: crear el archivo _salidas\loop\STOP.
#
#   powershell -ExecutionPolicy Bypass -File scripts\loop_desarrollo.ps1 -UnCicloDePrueba
#   powershell -ExecutionPolicy Bypass -File scripts\loop_desarrollo.ps1 -Ciclos 6 -HorasMax 8
#   ... -Prompt docs\loop\ciclo_mapa.md,docs\loop\<otro>.md   (varios: se alternan ciclo a ciclo)
param(
    [int]$Ciclos = 5,
    [double]$HorasMax = 6,
    [int]$MinutosCiclo = 90,
    [string]$Rama = "",
    [string]$Modelo = "opus",
    [string]$Esfuerzo = "high",
    [switch]$UnCicloDePrueba,
    [string[]]$Prompt = @("docs\loop\ciclo_mapa.md")
)
$ErrorActionPreference = "Stop"
$Raiz = Split-Path -Parent $PSScriptRoot
$Claude = Join-Path $env:USERPROFILE ".local\bin\claude.exe"
$Dir = Join-Path $Raiz "_salidas\loop"
$Prompts = @($Prompt | ForEach-Object { $_ -split "," } | Where-Object { $_ } | ForEach-Object { Join-Path $Raiz $_.Trim() })
foreach ($f in $Prompts) { if (-not (Test-Path $f)) { throw "No existe el procedimiento $f" } }
New-Item -ItemType Directory -Force $Dir | Out-Null
$Log = Join-Path $Dir "loop.log"
function Anotar($t) { $l = "{0}  {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $t; Write-Host $l; Add-Content -Path $Log -Value $l -Encoding utf8 }

Set-Location $Raiz
if (-not (Test-Path $Claude)) { throw "No esta Claude Code en $Claude" }
if (git status --porcelain) { throw "Hay cambios sin commit: hacer commit o stash antes de lanzar el loop." }
$base = (git rev-parse HEAD).Trim()
if (-not $Rama) { $Rama = "loop/" + (Get-Date -Format "yyyyMMdd_HHmm") }
git switch -c $Rama | Out-Null
if ($UnCicloDePrueba) { $Ciclos = 1 }
Remove-Item (Join-Path $Dir "STOP") -ErrorAction SilentlyContinue
Anotar "=== loop en $Rama desde $($base.Substring(0,8)): $Ciclos ciclos, $HorasMax h, $Modelo/$Esfuerzo, $(($Prompts | ForEach-Object { Split-Path -Leaf $_ }) -join ' + ')"
$t0 = Get-Date
$fallosSeguidos = 0
for ($i = 1; $i -le $Ciclos; $i++) {
    if (Test-Path (Join-Path $Dir "STOP")) { Anotar "STOP encontrado: fin"; break }
    if (((Get-Date) - $t0).TotalHours -ge $HorasMax) { Anotar "tope de $HorasMax h: fin"; break }
    $sello = Get-Date -Format "yyyyMMdd_HHmmss"
    $out = Join-Path $Dir "$sello`_c$i.json"
    $err = Join-Path $Dir "$sello`_c$i.err"
    $proc = $Prompts[($i - 1) % $Prompts.Count]
    Anotar "ciclo $i/$Ciclos ($(Split-Path -Leaf $proc)) ..."
    $p = Start-Process -FilePath $Claude -NoNewWindow -PassThru -RedirectStandardInput $proc `
        -RedirectStandardOutput $out -RedirectStandardError $err `
        -ArgumentList @("-p", "--model", $Modelo, "--effort", $Esfuerzo, "--permission-mode", "auto",
                        "--output-format", "json", "--fallback-model", "sonnet")
    if (-not $p.WaitForExit($MinutosCiclo * 60000)) {
        Stop-Process -Id $p.Id -Force
        Anotar "ciclo $i cortado a los $MinutosCiclo min"
        $fallosSeguidos++
    } else {
        $r = $null
        try { $r = Get-Content $out -Raw -Encoding utf8 | ConvertFrom-Json } catch { }
        if (-not $r) {
            Anotar ("ciclo {0}: sin JSON (codigo {1}). stderr: {2}" -f $i, $p.ExitCode, ((Get-Content $err -Raw) -replace "\s+", " ").Substring(0, [Math]::Min(300, (Get-Content $err -Raw).Length)))
            $fallosSeguidos++
        } else {
            $ultima = (($r.result -split "`n") | Where-Object { $_.Trim() } | Select-Object -Last 1)
            Anotar ("ciclo {0}: {1} | {2:N0} s, {3} turnos, costo equivalente US$ {4:N2}" -f $i, $ultima, ($r.duration_ms / 1000), $r.num_turns, $r.total_cost_usd)
            if ($r.is_error -or "$($r.result)" -match "(?i)usage limit|rate limit|limit reached") { Anotar "error o limite de uso: fin"; break }
            if ($ultima -match "NADA_QUE_HACER") { Anotar "nada que hacer: fin"; break }
            if ($ultima -match "^CICLO_OK") { $fallosSeguidos = 0 } else { $fallosSeguidos++ }
        }
    }
    if ($fallosSeguidos -ge 2) { Anotar "dos ciclos seguidos sin exito: fin"; break }
}
Anotar ("=== fin tras {0:N1} h. Commits en {1}:" -f ((Get-Date) - $t0).TotalHours, $Rama)
git log --oneline "$base..HEAD" | ForEach-Object { Anotar "  $_" }
Anotar "Revisar y, si sirve: git switch main; git merge $Rama"
