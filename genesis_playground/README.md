# Genesis CPU 실습 · 쇠구슬과 젤리

[EEVEE 영상](jelly.mp4) · [Blender 장면](jelly.blend) · [충돌 측정값](metrics.json) · [Blender 대조 결과](blender_check.json)

[![7프레임에서 쇠구슬이 젤리를 누른 모습](impact.png)](jelly.mp4)

Blender 4.5.9에서 `jelly.blend`를 열고 Space를 누른다. 시뮬레이션 결과가 파일 안에 들어 있어 재생에 Genesis나 MCP가 필요 없다. F1은 낙하 시작, F7은 기록된 표본 중 첫 충돌의 최대 눌림, F11은 첫 반발 직후다. 24fps로 0초부터 1.5초까지 양 끝을 포함한 37개 표본을 저장했다.

## Genesis 뷰어에서 입자 보기

Windows 탐색기에서 `open_genesis.cmd`를 더블클릭하거나 WSL Ubuntu 22.04에서 이 폴더로 이동해 `bash run_cpu.sh viewer`를 실행한다. WSLg가 필요하다. 창이 열려도 초기 컴파일이 끝날 때까지 잠시 기다린다.

뷰어는 `impact.npz`의 구체 자세와 젤리 입자 1,728개의 위치를 순서대로 읽어 조금 느리게 반복 재생한다. 다시 계산하려면 먼저 `bash run_cpu.sh impact`를 실행한다. 마우스 왼쪽 드래그로 회전하고 휠로 확대한다. Shift를 누른 채 왼쪽 드래그하면 시점을 평행 이동한다.

## 확인한 결과

- **CPU 낙하 시험** — 반지름 0.05 m 구체를 높이 0.50 m에서 놓았다. 0.2초의 중심 높이는 0.2997 m, 1초에는 0.04989 m였다. [drop.json](drop.json)에 120 Hz의 높이 기록이 있다.
- **강체–MPM 결합** — 반지름 0.04 m, 밀도 7,800 kg/m³인 구체의 계산 질량은 2.091 kg이다. 높이 0.345 m에서 한 변 0.18 m인 젤리 중앙으로 떨어뜨렸다. Genesis 기본 LegacyCoupler의 강체–MPM 결합 플래그와 CPU 텐서를 실행 중 확인했다.
- **대조 실험** — 같은 장면을 초기화한 뒤 구체를 수평으로 0.65 m 옮겨 젤리 옆으로 떨어뜨렸다. 초기 입자 위치가 동일함을 확인했다. F7(0.25초)에 젤리 위의 구체 중심은 147.34 mm, 옆으로 떨어진 구체는 38.18 mm였다. 이때 젤리 위의 구체는 이미 위로 0.159 m/s 움직였다.
- **눌림 측정** — 초기 최상층에서 중심축 반경 36 mm 안에 있던 입자를 두 실험에서 추적했다. 대조군과 충돌군 평균 높이 차는 첫 0.375초 중 F7에서 최대 46.16 mm였다. 이 값은 젤리 자체가 중력으로 눌리는 효과를 제외한다.

## 계산과 시각화의 경계

`simulate.py`가 Genesis의 강체와 탄성 MPM을 함께 계산한다. 탄성계수 24 kPa, 푸아송비 0.32, 밀도 1,000 kg/m³, 격자 간격 20 mm, 입자 간격 15 mm, 12³개 입자다. 1/240초마다 12개 서브스텝을 사용하고 10스텝마다 기록한다. 초기 짧은 시험에서 받은 시간 간격 경고에 따라 서브스텝을 6개에서 12개로 늘렸다. 접촉 영향 범위 설정 `coup_softness`를 0.002에서 0.0075로 바꾸면서 기록된 입자 중심의 최대 구체 침투가 약 10.4 mm에서 3.3 mm로 줄었다. 격자가 거친 정성 실습이므로 정밀한 재료 물성 측정에는 적합하지 않다.

| 데이터 | 내용 |
|---|---|
| [impact.npz](impact.npz) | 초 단위 seconds, 구체 position(m), quaternion_wxyz, velocity(m/s), radius(m), particles(37 × 1728 × 3, m) |
| [control.npz](control.npz) | 최초 0.375초의 비접촉 대조군 위치와 입자 좌표 |
| [pilot.npz](pilot.npz) | 최종 설정으로 다시 실행한 0.375초짜리 소규모 시험 |

`import_genesis.py`는 초기 규칙 격자에서 외곽 입자 728개를 선택해 매 프레임 같은 입자들을 메시로 연결한다. 바닥 쪽만 입자 반경까지 연장하고, 표면은 Subdivision으로 매끄럽게 표시한다. 실제 표면은 입자 중심과 차이가 날 수 있다. 반투명은 EEVEE의 알파 블렌딩으로 표현했다. 중앙 충돌이라 구체 회전은 극히 작다.

Blender는 구체의 변환과 젤리의 셰이프 키로 표본을 재생한다. 별도의 물리 월드는 없다. 저장본을 다시 열고 평활화 전 정점과 구체 변환을 37프레임 모두 비교했다. 원본과의 최대 성분 오차는 Blender의 단정밀도에서 0이었다.

## 다시 실행하기

설치 기준은 [Genesis 공식 저장소](https://github.com/Genesis-Embodied-AI/Genesis)와 [설치 문서](https://genesis-world.readthedocs.io/en/latest/user_guide/overview/installation.html)다. WSL Ubuntu 22.04에서 전용 Python 3.12.16, Genesis World 1.5.1, PyTorch 2.15.0+cpu를 사용했다. 전용 폴더는 `~/.venvs/genesis-playground`다. uv와 Python, 가상환경, uv 캐시를 이곳에 분리했다.

Linux x86_64용 배포 메타데이터가 요구하는 GPU 배치 렌더러 `gs-madrona`는 CUDA 의존성 때문에 제외했다. 따라서 `uv pip check`는 이 패키지 하나를 누락으로 보고한다. CPU 실습은 이 렌더러를 호출하지 않는다. 제공한 실행 스크립트는 CPU용 패키지 목록만 설치한다.

기존 결과를 보존하려면 빈 폴더에 Python 파일과 `run_cpu.sh`, `requirements-cpu.txt`만 복사한 후 실행한다. WSL 셸에서 아래 명령을 순서대로 실행하면 해당 폴더의 동명 데이터 파일이 갱신된다.

```bash
bash run_cpu.sh drop
bash run_cpu.sh pilot
bash run_cpu.sh impact
```

같은 폴더에서 Windows PowerShell로 실행한다. Blender 가져오기는 기존 `jelly.blend`가 있으면 중단한다. 이미 저장된 모델은 두 번째 명령부터 검증할 수 있다.

```powershell
$b = 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'
& $b -b --factory-startup --python-exit-code 1 -P import_genesis.py
& $b -b jelly.blend --python-exit-code 1 -P import_genesis.py -- verify
& $b -b jelly.blend -o '//frames/impact_####' -F PNG -a
ffmpeg -n -framerate 24 -i 'frames/impact_%04d.png' -frames:v 37 -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart jelly.mp4
```
