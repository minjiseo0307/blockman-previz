# 15컷 시네마틱 프리비즈 최종본 — 컷별 렌더(Blender 3개 병렬) → VSE 조립(전환·그레이딩·비네트) → MP4
# 사용: PowerShell에서  .\render_15cuts.ps1
# Blender 경로가 다르면 먼저:  $env:BLENDER = 'D:\경로\blender.exe'
$ErrorActionPreference = 'Stop'
$blender = if ($env:BLENDER) { $env:BLENDER } else { 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' }
if (-not (Test-Path -LiteralPath $blender)) { "Blender를 찾을 수 없음: $blender  →  `$env:BLENDER 에 blender.exe 경로를 지정하세요"; exit 1 }
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$script = Join-Path $here 'film_15cuts.py'
$frames = Join-Path ([IO.Path]::GetTempPath()) 'previz_film_frames'
$out = Join-Path $here '최종본_15컷_60초.mp4'
New-Item -ItemType Directory -Force $frames | Out-Null

# 프레임 수가 비슷하도록 컷을 세 묶음으로 나눈다
$groups = @('C03,C15,C04,C10,C02', 'C09,C08,C14,C05,C11', 'C01,C07,C12,C13,C06')

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$i = 0
$procs = foreach ($g in $groups) {
    $i++
    $log = Join-Path $frames "log_$i.txt"
    Start-Process -FilePath $blender -PassThru -NoNewWindow `
        -ArgumentList @('-b', '--factory-startup', '--python-exit-code', '1', '-P', "`"$script`"", '--', 'render', $g, "`"$frames`"") `
        -RedirectStandardOutput $log -RedirectStandardError ($log + '.err')
}
$procs | Wait-Process
$tRender = $sw.Elapsed.TotalSeconds
if ($procs | Where-Object { $_.ExitCode -ne 0 }) { "컷 렌더 실패 — $frames\log_*.txt 확인"; exit 1 }

$alog = Join-Path $frames 'log_assemble.txt'
$p = Start-Process -FilePath $blender -PassThru -NoNewWindow -Wait `
    -ArgumentList @('-b', '--factory-startup', '--python-exit-code', '1', '-P', "`"$script`"", '--', 'assemble', "`"$frames`"", "`"$out`"") `
    -RedirectStandardOutput $alog -RedirectStandardError ($alog + '.err')
$sw.Stop()
if ($p.ExitCode -ne 0) { "조립 실패 — $alog 확인"; exit 1 }

"컷 렌더: {0:N1}초 / 조립·인코딩: {1:N1}초" -f $tRender, ($sw.Elapsed.TotalSeconds - $tRender)
"전체 생성 시간: {0:N1}초 ({1:N2}분)" -f $sw.Elapsed.TotalSeconds, $sw.Elapsed.TotalMinutes
"{0}  {1:N1} MB" -f (Split-Path -Leaf $out), ((Get-Item $out).Length / 1MB)
Remove-Item -Recurse -Force $frames
