# 13컷 콘티(최종본) — 컷별 프리비즈 13편(.blend + .mp4)을 새로 렌더하고, 합쳐서 60초 최종본을 만든다.
# 결과: 13컷_최종\컷01~13.mp4, 컷01~13.blend, 최종편집.blend, 최종_60초.mp4
# 사용: PowerShell에서  .\render_13cuts.ps1
# Blender 경로가 다르면 먼저:  $env:BLENDER = 'D:\경로\blender.exe'
$ErrorActionPreference = 'Stop'
$blender = if ($env:BLENDER) { $env:BLENDER } else { 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' }
if (-not (Test-Path -LiteralPath $blender)) { "Blender를 찾을 수 없음: $blender  →  `$env:BLENDER 에 blender.exe 경로를 지정하세요"; exit 1 }
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$script = Join-Path $here 'film_13cuts.py'
$cutdir = Join-Path $here '13컷_최종'
$frames = Join-Path ([IO.Path]::GetTempPath()) 'previz_13cuts_frames'
$out = Join-Path $cutdir '최종_60초.mp4'
New-Item -ItemType Directory -Force $frames, $cutdir | Out-Null

# 프레임 수가 비슷하도록 컷을 세 묶음으로 나눠 Blender 3개로 동시에 렌더
$groups = @('K09,K03,K11,K02', 'K08,K10,K13,K04', 'K05,K01,K06,K07,K12')

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$i = 0
$procs = foreach ($g in $groups) {
    $i++
    $log = Join-Path $frames "log_$i.txt"
    Start-Process -FilePath $blender -PassThru -NoNewWindow `
        -ArgumentList @('-b', '--factory-startup', '--python-exit-code', '1', '-P', "`"$script`"", '--', 'cuts', $g, "`"$frames`"", "`"$cutdir`"") `
        -RedirectStandardOutput $log -RedirectStandardError ($log + '.err')
}
$procs | Wait-Process
$tCuts = $sw.Elapsed.TotalSeconds
if ($procs | Where-Object { $_.ExitCode -ne 0 }) { "컷 렌더 실패 — $frames\log_*.txt 확인"; exit 1 }

$alog = Join-Path $frames 'log_final.txt'
$p = Start-Process -FilePath $blender -PassThru -NoNewWindow -Wait `
    -ArgumentList @('-b', '--factory-startup', '--python-exit-code', '1', '-P', "`"$script`"", '--', 'final', "`"$cutdir`"", "`"$out`"") `
    -RedirectStandardOutput $alog -RedirectStandardError ($alog + '.err')
$sw.Stop()
if ($p.ExitCode -ne 0) { "최종 편집 실패 — $alog 확인"; exit 1 }

"컷 13편 렌더: {0:N1}초 / 최종 편집·인코딩: {1:N1}초" -f $tCuts, ($sw.Elapsed.TotalSeconds - $tCuts)
"전체 생성 시간: {0:N1}초 ({1:N2}분)" -f $sw.Elapsed.TotalSeconds, $sw.Elapsed.TotalMinutes
Get-ChildItem $cutdir | Sort-Object Name | ForEach-Object { "{0}  {1:N1} MB" -f $_.Name, ($_.Length / 1MB) }
Remove-Item -Recurse -Force $frames
