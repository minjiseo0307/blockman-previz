# 프리비즈 9편 렌더 — Blender 3개를 병렬로 돌리고 전체 시간을 잰다.
# 사용: PowerShell에서  .\render_scenes.ps1
# Blender 경로가 다르면 먼저:  $env:BLENDER = 'D:\경로\blender.exe'
$ErrorActionPreference = 'Stop'
$blender = if ($env:BLENDER) { $env:BLENDER } else { 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' }
if (-not (Test-Path -LiteralPath $blender)) { "Blender를 찾을 수 없음: $blender  →  `$env:BLENDER 에 blender.exe 경로를 지정하세요"; exit 1 }
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$script = Join-Path $here 'previz_blender.py'
$groups = @('1,4,7', '2,5,8', '3,6,9')

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$procs = foreach ($g in $groups) {
    $log = Join-Path $here ("render_log_" + $g.Replace(',', '') + ".txt")
    Start-Process -FilePath $blender -PassThru -NoNewWindow `
        -ArgumentList @('-b', '--factory-startup', '--python-exit-code', '1', '-P', "`"$script`"", '--', $g) `
        -RedirectStandardOutput $log -RedirectStandardError ($log + '.err')
}
$procs | Wait-Process
$sw.Stop()

$failed = $procs | Where-Object { $_.ExitCode -ne 0 }
"전체 생성 시간: {0:N1}초 ({1:N2}분)" -f $sw.Elapsed.TotalSeconds, $sw.Elapsed.TotalMinutes
if ($failed) { "실패한 프로세스 있음 — render_log_*.txt 확인"; exit 1 }
Get-ChildItem $here -Filter '장면*.mp4' | Sort-Object Name | ForEach-Object { "{0}  {1:N1} MB" -f $_.Name, ($_.Length / 1MB) }
