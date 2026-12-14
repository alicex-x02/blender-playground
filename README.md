# Blender Playground

Codex에서 자연어로 Blender 장면을 만들고, MCP를 통해 Blender Python API(`bpy`)로 결과를 확인하는 실험 저장소입니다. 첫 실험에서는 기본 장면을 읽고 물체와 조명을 배치한 뒤, 저장한 파일을 다시 열어 렌더링했습니다.

![회색 바닥 위에 놓인 빨간 구체와 파란 큐브](./blender_mcp_test.png)

## 테스트 장면 열기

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
