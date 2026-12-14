# Blender Playground

Codex에서 자연어로 Blender 장면을 만들고, MCP를 통해 Blender Python API(`bpy`)로 결과를 확인하는 실험 저장소입니다. 첫 실험에서는 기본 장면을 읽고 물체와 조명을 배치한 뒤, 저장한 파일을 다시 열어 렌더링했습니다.

## Genesis로 시뮬레이션한 쇠구슬과 젤리

[![쇠구슬이 청록색 젤리 큐브를 누르고 다시 튀어 오르는 모습](./genesis_playground/jelly.gif)](./genesis_playground/jelly.mp4)

[원본 영상](./genesis_playground/jelly.mp4) · [Blender 장면](./genesis_playground/jelly.blend) · [실행 및 재현 방법](./genesis_playground/README.md) · [시뮬레이션 코드](./genesis_playground/simulate.py) · [입자 데이터](./genesis_playground/impact.npz)

WSL에서 Genesis의 CPU 백엔드로 쇠구슬과 젤리 입자 1,728개의 상호작용을 계산했습니다. 구체가 젤리 옆으로 떨어지는 대조군과 비교하면, 충돌 실험에서 젤리 윗면 중앙은 **0.25초에 약 46mm 더 눌렸습니다.** Blender에서는 기록한 좌표로 젤리 표면을 재구성하고 EEVEE로 렌더링했습니다.

- **완성된 장면**은 Blender에서 `jelly.blend`를 열고 **Space**를 눌러 재생합니다. Genesis 설치 없이 볼 수 있습니다.
- **입자 움직임**은 Windows에서 저장소를 내려받은 뒤 `genesis_playground/open_genesis.cmd`를 더블클릭해 확인합니다. WSL Ubuntu 22.04와 WSLg가 필요합니다.

## 도미노 연쇄 충돌 실험

경사로를 굴러온 빨간 구체가 첫 도미노를 친 뒤, **71프레임(2.92초)** 에 10번 도미노의 조건만 바꿨습니다. 10번을 제거하면 연쇄가 9번에서 멈췄습니다. 질량을 10배로 늘리면 20개가 모두 쓰러졌고, 마지막 도미노는 원본보다 7프레임(약 0.29초) 늦게 쓰러졌습니다.

[9초 비교 영상](./domino_experiment/comparison.mp4) · [실험 보고서와 재현 방법](./domino_experiment/experiment_summary.md) · [프레임별 궤적 데이터](./domino_experiment/trajectories.json) · [Python 코드](./domino_experiment/experiment.py)

[![108프레임에서 쓰러진 도미노는 원본 12개, 제거 조건 9개, 질량 증가 조건 8개입니다.](./domino_experiment/comparison.png)](./domino_experiment/comparison.mp4)

| Blender 장면 | 10번 도미노 조건 | 최종 전도 수 | 마지막 전도 시점 |
|---|---|---:|---:|
| [원본](./domino_experiment/original.blend) | 0.32 kg 유지 | 20/20 | 135프레임 |
| [A · 제거](./domino_experiment/counterfactual_remove.blend) | 충돌과 화면 표시에서 제외 | 9/19 | 91프레임 |
| [B · 질량 증가](./domino_experiment/counterfactual_mass.blend) | 0.32 kg → 3.20 kg | 20/20 | 142프레임 |

세 장면은 Blender 강체 시뮬레이션으로 계산했고, 개입 전 70프레임의 궤적이 일치했습니다. 수직에서 60° 이상 기울면 쓰러진 것으로 집계했습니다. 표의 파일을 Blender 4.5에서 열고 3D 뷰포트에서 **Space**를 누르면 저장된 시뮬레이션을 바로 재생할 수 있습니다.

## 미쿠 보행 애니메이션

[영상 보기 또는 다운로드](./miku_walk.mp4) · [애니메이션 장면](./miku_walk.blend) · [정적 모델](./miku_chibi.blend)

[![보행 애니메이션의 114번째 프레임](./miku_walk_preview.png)](./miku_walk.mp4)

Blender 4.5에서 `miku_walk.blend`를 열고 3D 뷰포트에 마우스를 올린 뒤 **Space**를 누르면 6초 동안 12걸음을 걷습니다. 정면 카메라는 캐릭터를 따라 움직입니다. 다시 재생할 때는 첫 위치로 돌아갑니다.

17개 본으로 구성한 리그가 몸통과 머리, 팔다리, 트윈테일을 제어합니다. 발이 닿아 있는 동안에는 바닥 기준 위치를 고정했습니다. 트윈테일은 양쪽을 세 구간씩 나눠 끝으로 갈수록 늦게 흔들리도록 키프레임을 넣었습니다.

### 재현 방법

[모델 생성 코드](./miku_chibi.py)로 만든 정적 모델이 저장소에 포함돼 있습니다. 아래 PowerShell 명령은 이 모델과 [보행 스크립트](./miku_walk.py)를 사용해 별도 폴더에 장면과 미리보기를 생성합니다. 같은 이름의 결과물이 이미 있으면 새 폴더를 지정하세요.

```powershell
$blender = "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"
& $blender -b .\miku_chibi.blend --python-exit-code 1 -P .\miku_walk.py -- .\rebuild
```

저장된 장면에서 144프레임 전체를 EEVEE로 렌더링하고 FFmpeg로 무음 MP4를 만들려면 다음 명령을 사용합니다. 출력 해상도는 1024 × 1024이고 초당 24프레임입니다.

```powershell
& $blender -b .\miku_walk.blend -o "//walk_frames/walk_####" -F PNG -s 1 -e 144 -a
ffmpeg -n -framerate 24 -start_number 1 -i "walk_frames/walk_%04d.png" -frames:v 144 -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart walk_render.mp4
```

## 테스트 장면 열기

![회색 바닥 위에 놓인 빨간 구체와 파란 큐브](./blender_mcp_test.png)

저장소를 복제하고 Blender에서 [blender_mcp_test.blend](./blender_mcp_test.blend)를 엽니다. 장면을 열고 살펴보는 데는 MCP가 필요하지 않습니다.

```powershell
git clone https://github.com/alicex-x02/blender-playground.git
cd blender-playground
```

`MCP Studio` 장면에는 메시 3개, 카메라 1대, 면 조명 2개가 있습니다. 구체와 큐브는 모두 바닥에 닿아 있습니다.

| 객체 | 중심 좌표 (X, Y, Z) | 크기 |
| --- | --- | --- |
| Red Sphere | (-1.38, -0.18, 1.1) | 반지름 1.1 |
| Blue Cube | (1.42, 0.25, 1.0) | 한 변 2 |
| Gray Floor | (0, 0, 0) | 60 × 60 |

저장된 장면은 EEVEE에서 960 × 540으로 렌더링하도록 설정했습니다. 위 미리보기는 파일을 다시 열어 Cycles CPU에서 4샘플, 576 × 324로 렌더링한 결과입니다.

## Codex로 장면 제어하기

Windows 11에서 Blender 4.5.9 LTS, Codex CLI 0.177.4, uvx 0.13.15, mcp-for-blender 2.5.2로 연결을 확인했습니다. Blender와 Codex 모두 Windows에서 실행했습니다.

1. Blender MCP 애드온이 없는 경우 PowerShell에서 `uvx mcp-for-blender setup`을 실행합니다.
2. Blender에서 테스트 파일을 열고 MCP 서버가 실행 중인지 확인합니다. 자동으로 시작되지 않으면 3D 뷰포트에서 **N → MCP for Blender → Connect to MCP server**를 선택합니다.
3. `codex mcp list`에서 `blender`가 이미 등록돼 있으면 다음 명령은 건너뜁니다. 등록이 필요한 경우 `codex`와 `uvx`를 실행할 수 있는 PowerShell에서 아래 명령을 실행합니다.

```powershell
codex mcp add blender -- uvx mcp-for-blender --host 127.0.0.1 --port 9876
```

4. 새 Codex 대화에서 아래 요청으로 연결을 확인합니다.

> Blender MCP의 get_scene_info로 현재 장면 이름과 객체별 이름, 위치, 재질을 알려줘. 장면은 변경하지 마.

응답에 `MCP Studio`와 위 표의 세 물체, `Camera`, `Key`, `Fill`이 표시되면 테스트 파일을 정상적으로 읽은 것입니다.

MCP는 Blender 안에서 Python 코드를 실행할 수 있습니다. 애드온의 수신 주소는 `localhost`로 유지하고 신뢰할 수 있는 코드만 실행하세요.

## 다음 실험

현재 파일은 정적 장면입니다. 물리 시뮬레이션을 시작할 때는 원본을 보존하도록 다음과 같이 요청할 수 있습니다.

> 현재 장면을 drop_test.blend로 복사하고 복사본에서만 작업해 줘. 빨간 구체 중심의 Z 좌표를 5로 올리고 구체에는 Active, 바닥에는 Passive 강체를 설정해 줘. 1~120프레임에서 구체의 월드 좌표를 기록하고 처음 바닥에 닿는 프레임을 알려줘.

## 참고 문서

- [MCP for Blender 설치 및 설정](https://github.com/ahujasid/mcp-for-blender)
- [Codex MCP 설정](https://developers.openai.com/codex/mcp/)
