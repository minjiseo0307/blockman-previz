# blockman-previz

**콘티를 3D 블록 인형 프리비즈(사전 시각화)로 바꾸는 Blender 파이썬 파이프라인**
*A Blender Python pipeline that turns a written storyboard into blocked-out 3D previz.*

[English](#english) · [한국어](#한국어)

![「워크맨」 13컷 프리비즈 중 12컷 — 이 저장소의 test 모드로 렌더](docs/preview.png)

---

## 한국어

### 왜 만들었나

AI 영상 생성은 한 컷 한 컷에 크레딧과 시간이 듭니다. 그런데 컷을 다 뽑아 놓고 이어 붙여 보면 동선이 안 맞거나, 카메라가 튀거나, 60초가 넘치는 일이 자주 생깁니다.

이 파이프라인은 **생성 전에** 이 문제를 잡습니다. 콘티의 각 컷을 직육면체 3개짜리 '블록맨' 인형으로 블로킹하고, 실제 길이·카메라·전환까지 넣은 60초 프리비즈 영상을 자동으로 만듭니다. 프리비즈로 구도와 타이밍을 확정한 뒤에 AI 영상 생성으로 넘어가면 됩니다.

60초 가족드라마 「워크맨」(1997년 IMF 시기의 아빠와 딸 이야기)의 프리비즈를 이 코드로 만들었고, 완성작은 'AI 내 삶은 영화로' 공모전에서 **최우수상(1등)** 을 받았습니다. 코드는 [Claude Code](https://claude.com/claude-code)와 함께 작성했습니다.

### 할 수 있는 것

- **블록맨 인형**: 하체·상체·머리 3개 블록. 인물마다 색을 고정해서, 나이가 달라져도(17세 ↔ 46세) 같은 색 계열로 같은 사람임을 알아볼 수 있습니다.
- **연기**: 걷기(`go`), 돌아보기(`face`), 숙이기(`lean`), 고개(`head`), 앉기(`sit`), 눕기(`lie`)를 프레임 단위로 키 입력.
- **소품**: 소품을 인물의 가슴 앞에 붙였다 떼었다 하며 주고받기(`Prop().fix / att / tr`).
- **카메라**: 위치와 바라볼 지점만 주면 자동으로 방향 계산. 한 컷 안에서 카메라 여러 대 전환, 피사계 심도.
- **편집**: 컷별 렌더 → 시대별 색 보정(현재 / 1997 낮 / 1997 밤)·비네트 → 디졸브·오버랩·페이드 → 60초 MP4. 편집 프로젝트(`.blend`)도 저장되어 Blender 비디오 편집기에서 열 수 있습니다.
- **빠른 확인**: `test` 모드는 컷마다 몇 장만 저해상도로 찍어 콘택트 시트 PNG 하나로 보여 줍니다.

### 준비물

- [Blender](https://www.blender.org/) 5.2 (이 버전에서 만들고 확인했습니다)
- Windows PowerShell (`.ps1` 일괄 렌더 스크립트용). `blender` 명령은 macOS·Linux에서도 똑같이 쓸 수 있습니다.

이 폴더에서 PowerShell을 열고, 먼저 Blender 경로를 알려 주세요. 기본 위치에 설치했다면 그대로 쓰면 됩니다.

```powershell
$env:BLENDER = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
```

### 사용법

**1) 빠른 확인 — 콘택트 시트**

```powershell
& $env:BLENDER -b --factory-startup --python-exit-code 1 -P film_13cuts.py -- test K01,K09 .\미리보기
```

`미리보기\test_K01.png`, `test_K09.png` 가 생깁니다.

**2) 13컷 60초 최종 프리비즈**

```powershell
.\render_13cuts.ps1
```

"스크립트를 실행할 수 없습니다"라는 오류가 나면 `powershell -ExecutionPolicy Bypass -File .\render_13cuts.ps1` 로 실행하세요.

Blender 3개를 병렬로 돌려 컷을 렌더한 뒤 하나로 편집합니다(제 PC에서 약 2분 30초). 결과는 `13컷_최종\` 폴더에 생깁니다.

| 파일 | 내용 |
|---|---|
| `컷01.mp4` ~ `컷13.mp4` | 컷별 영상 (색 보정·비네트 적용) |
| `컷01.blend` ~ `컷13.blend` | 컷별 Blender 장면 — 직접 열어서 수정 가능 |
| `최종편집.blend` | 컷 배치·전환이 들어 있는 편집 프로젝트 |
| `최종_60초.mp4` | 완성 프리비즈 (1280×720, 18fps, 60초) |

**3) 다른 버전**

- `.\render_scenes.ps1` — 장소·사건 기준 9장면, 장면당 10초 블로킹 (`previz_blender.py`)
- `.\render_15cuts.ps1` — 13컷으로 줄이기 전의 15컷 버전 (`film_15cuts.py`)

### 파일 구성

| 파일 | 역할 |
|---|---|
| `previz_blender.py` | 핵심 도구: 블록맨 인형(`Char`), 소품(`Prop`), 카메라(`Cam`), 키 입력 함수, 9장면 블로킹 |
| `film_15cuts.py` | 세트·조명·눈·피사계 심도 도구, 렌더·조립, 15컷 연출 |
| `film_13cuts.py` | 최종 13컷 연출, 컷별 색 보정, 최종 편집 |
| `render_*.ps1` | 병렬 일괄 렌더 스크립트 |
| `docs/scene-prompts.ko.md` | 장면별 프리비즈 프롬프트 — 인물 색표, 카메라·프레임 규칙, 장면 1~9 |
| `docs/storyboard-13cuts.png` | 입력으로 쓴 13컷 콘티 |

### 내 이야기로 바꾸기

**1. 인물 만들기** — `previz_blender.py`의 `SPEC`

```python
SPEC = {
    # 키: d = (하체, 상체, 머리) 각각 (폭, 깊이, 높이) 미터 / c = (머리, 상체, 하체) 색
    'SY': dict(d=((0.30, 0.20, 0.78), (0.40, 0.22, 0.59), (0.20, 0.20, 0.23)),
               c=('#FFA3CB', '#F0559A', '#A82A64')),
    # stoop=12.0 을 넣으면 상체가 12° 굽은 노인 체형
}
```

**2. 컷 연출하기** — `film_13cuts.py`에 `def K01(N):` 같은 함수를 만듭니다. `N`은 그 컷의 전체 프레임 수입니다.

```python
def K01(N):
    F.light_2026()                        # 조명
    F.living_2026()                       # 세트
    sy = Char('SY', (1.9, 3.1, 0), 0)     # 인물: 위치 (x, y, z), 바라보는 방향(도)
    sy.go(10, 28, 0.77, 2.42)             # 10→28프레임 동안 (0.77, 2.42)로 걸어감
    mj = Char('MJ46', (0.0, 1.95, 0), 0)
    mj.lean(15, 22, fwd=15)               # 15→22프레임 동안 상체를 15° 숙임
    c = Cam('A', 1, 32)                   # 1프레임부터 쓰는 카메라 A, 32mm
    c.key(1, (0.9, -2.6, 1.35), (0.9, 3.0, 0.95))   # (카메라 위치, 바라볼 지점)
    c.key(N, (0.9, -2.2, 1.33), (0.9, 3.0, 0.95))   # 끝까지 천천히 푸시인
    return 0.0                            # 노출 보정값
```

**3. 편집 목록 고치기** — `film_13cuts.py`의 `SHOTS`, `TRANS`, `ERA`

```python
SHOTS = [
    # (ID, 함수, 본편 길이(프레임), 앞 핸들, 뒤 핸들, 메모)   18프레임 = 1초
    ('K01', K01, 63, 0, 0, '현재·거실 풀샷 (0–3.5초)'),
    ...
]
TRANS = [('K02', 'K03', 12)]   # K02 → K03 을 12프레임 디졸브 (핸들 프레임이 겹쳐짐)
ERA = {'K01': 'now', ...}      # 컷별 색 보정: now / day97 / night97
```

길이를 바꾼 뒤 `test` 모드로 몇 컷만 먼저 확인하고 전체를 렌더하세요.

### 라이선스

[MIT](LICENSE) — 자유롭게 쓰고, 고치고, 상업적으로 써도 됩니다. 출처만 남겨 주세요.

---

## English

### Why

AI video generation costs credits and time for every shot. When you finally cut the shots together, the blocking doesn't match, the camera jumps, or the piece runs over 60 seconds.

This pipeline catches that **before** you generate anything. Each storyboard cut is blocked with "blockman" figures made of three boxes, and the script automatically renders a timed 60-second previz with real cut lengths, cameras and transitions. Lock composition and timing in previz first, then move on to AI video generation.

I used it to previz "Walkman" (워크맨), a 60-second family drama about a father and daughter during Korea's 1997 IMF crisis. The finished film won **1st place** at the "AI 내 삶은 영화로" AI film contest. The code was written with [Claude Code](https://claude.com/claude-code).

### Features

- **Blockman figures**: lower body, upper body and head. Each character keeps one color family, so the same person reads as the same person across ages (17 ↔ 46).
- **Acting**: keyframed walking (`go`), turning (`face`), leaning (`lean`), head moves (`head`), sitting (`sit`) and lying down (`lie`).
- **Props**: props attach to and detach from a character's chest, so objects can be handed over (`Prop().fix / att / tr`).
- **Cameras**: give a position and a look-at point; orientation is computed for you. Multiple cameras per cut, depth of field.
- **Editing**: per-cut render → per-era color grade (present / 1997 day / 1997 night) and vignette → dissolves, overlaps and fades → 60-second MP4. The edit is also saved as a `.blend` you can open in Blender's Video Sequencer.
- **Quick check**: `test` mode renders a few low-res frames per cut into one contact-sheet PNG.

### Requirements

- [Blender](https://www.blender.org/) 5.2 (built and tested on this version)
- Windows PowerShell for the `.ps1` batch scripts. The `blender` commands work the same on macOS and Linux.

Open PowerShell in this folder and set the Blender path first (this is the default install location):

```powershell
$env:BLENDER = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
```

### Usage

```powershell
# Contact sheets for cuts K01 and K09
& $env:BLENDER -b --factory-startup --python-exit-code 1 -P film_13cuts.py -- test K01,K09 .\preview

# Full 13-cut, 60-second previz (3 Blender processes in parallel) → 13컷_최종\
.\render_13cuts.ps1

# Other versions: 9 scenes x 10 s / earlier 15-cut version
.\render_scenes.ps1
.\render_15cuts.ps1
```

If Windows refuses to run scripts, use `powershell -ExecutionPolicy Bypass -File .\render_13cuts.ps1`.

`render_13cuts.ps1` writes per-cut MP4s and `.blend` files, an edit project (`최종편집.blend`) and the final `최종_60초.mp4` (1280×720, 18 fps).

### Adapting it to your story

1. **Characters**: edit `SPEC` in `previz_blender.py`. Each entry has box sizes for lower body, upper body and head (width, depth, height in meters) and three hex colors (head, upper, lower).
2. **Cuts**: write one function per cut in `film_13cuts.py` (`def K01(N):`). Build the set and lights, place `Char`s, keyframe their actions, add `Cam`s, and return an exposure value. See the Korean example above.
3. **Edit list**: `SHOTS` sets each cut's length and handles (18 frames = 1 s), `TRANS` sets dissolves, `ERA` picks the color grade.

Scene prompts, the character color table and frame conventions (in Korean) are in [`docs/scene-prompts.ko.md`](docs/scene-prompts.ko.md).

### License

[MIT](LICENSE)
