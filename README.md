# Tele-Delto: 웹캠 기반 로봇 손 원격조작 & 데이터 파이프라인

<!-- TODO: 완성되면 여기에 '내 손 + 로봇 손'이 나란히 움직이는 GIF를 넣으세요 (assets/demo.gif) -->
<!-- ![demo](assets/demo.gif) -->

> 웹캠 하나로 사람 손을 추적해서 테솔로 **DG-5F** 로봇 손 모델이 실시간으로 따라 움직이게 하고,
> 그 과정의 데이터를 기록하고 분석하는 원격조작(teleoperation) 프로젝트입니다.

![CI](https://github.com/<your-id>/tele-delto/actions/workflows/ci.yml/badge.svg)

## 왜 만들었나

다관절 로봇 손을 학습시키려면 **사람의 시연 데이터**가 필요합니다. 비싼 장비 없이 웹캠만으로
"사람 손 → 로봇 손" 동작 변환(retargeting)과 데이터 수집 흐름을 직접 구현해 보는 것이 목표입니다.
백테스팅 플랫폼을 만들며 익힌 **시계열 데이터 기록 → 재생 → 지표 평가** 방식을 로봇 데이터에 적용했습니다.

테솔로 공식 튜토리얼([tesollo_ros2_tutorial_example](https://github.com/tesollodelto/tesollo_ros2_tutorial_example))은
상위 리타게팅 노드가 보낸 관절 목표를 `hand_command_bridge`가 받아 컨트롤러로 전달하는 구조이고,
리타게팅 노드 자리는 테스트용 `fake_target`으로 채워져 있습니다. 이 프로젝트의 목표는 **그 자리를 실제 사람 손 입력으로 대체**하는 것입니다.

## ROS 2 연동 (테솔로 공식 드라이버, mock hardware)

![ROS 2 webcam teleop](assets/ros2_webcam_teleop.gif)

테솔로 튜토리얼의 `fake_target` 자리에 웹캠 입력 노드(`udp_to_hand_target`)를 넣어,
브리지와 드라이버는 그대로 둔 채 RViz의 DG-5F를 사람 손으로 움직인다.

| before (튜토리얼) | after (이 프로젝트) |
|---|---|
| ![](assets/rqt_graph_before.png) | ![](assets/rqt_graph_after.png) |

- `/hand_target` 발행: 가짜 입력 29.6 Hz, 웹캠 입력 14.6 Hz (병목은 손 인식 구간)
- 입력이 0.3초 끊기면 마지막 자세 유지 (테솔로 브리지 안전장치)
- 실행 방법: [docs/ROS2.md](docs/ROS2.md)

## 구조

```mermaid
flowchart LR
    A[웹캠] --> B[MediaPipe<br/>손 랜드마크 21개]
    B --> C[관절 각도 계산<br/>벡터 내적]
    C --> D[EMA 필터<br/>떨림 제거]
    D -->|UDP| E[관절 매핑<br/>config/joint_map.dg5f_right.json]
    E --> F[MuJoCo<br/>DG-5F 모델]
    D --> G[(CSV 기록)]
    G --> H[분석<br/>떨림·지연 지표]
```

| 모듈 | 역할 | 의존성 |
|---|---|---|
| `retarget/core.py` | 손 랜드마크 → 관절 각도, EMA 필터, 관절 범위 매핑 | numpy만 |
| `retarget/mapping.py` | 사람 각도 → 로봇 관절 이름과 값 (JSON 설정으로 분리) | numpy만 |
| `config/joint_map.dg5f_right*.json` | DG-5F 오른손 매핑 (MuJoCo용 `joint_*`, ROS 2용 `rj_dg_*`) | — |
| `retarget/transport.py` | 프로세스 간 UDP 통신 (ROS 2 토픽으로 교체 예정) | 표준 라이브러리 |
| `webcam_demo.py` | 손 추적, 각도 표시, CSV 기록, UDP 전송 | MediaPipe, OpenCV |
| `teleop_mujoco.py` | UDP 수신 → MuJoCo 로봇 손 구동, 지연 통계 | MuJoCo |
| `analyze.py` | 떨림 감소율, 필터 지연 추정, 그래프 | pandas, matplotlib |

**설계 포인트**
- 핵심 로직(`retarget/`)은 카메라·시뮬레이터·ROS에 의존하지 않아서 **웹캠 없이 단위 테스트**할 수 있고, CI에서 자동으로 검증됩니다.
- 웹캠과 시뮬레이터를 **별도 프로세스**로 나눴습니다. macOS GUI 메인 스레드 충돌을 피하면서, ROS 2의 publisher/subscriber와 같은 구조가 됩니다.
- 로봇 관절 매핑은 코드가 아니라 **설정 파일**에 둡니다. 로봇 모델이 바뀌어도 코드를 수정하지 않습니다.

## 결과

<!-- TODO: docs/RESULTS.md 의 측정값을 요약해서 채우세요 -->
| 지표 | 값 |
|---|---|
| 손 추적 FPS (MacBook ○○) | ○○ fps |
| EMA(α=0.3) 떨림 감소율 | ○○ % |
| EMA로 인한 지연 | ○○ ms |
| 프로세스 간 전송 지연 (p95) | ○○ ms |

## 실행 방법

```bash
make setup     # 가상환경, 패키지, 손 모델 다운로드, 테스트
make model     # 테솔로 DG-5F 모델 받기
make demo      # 1단계: 웹캠 손 추적
make record    # 2단계: data/run.csv 로 기록
make analyze   # 2단계: 분석 그래프
make view      # 3단계: DG-5F 3D 확인
make teleop    # 4단계: (다른 터미널에서 make send)
```
자세한 설치 방법은 [docs/SETUP_MAC.md](docs/SETUP_MAC.md)를 보세요.

## 로드맵

[docs/ROADMAP.md](docs/ROADMAP.md)에서 진행 상황을 체크리스트로 관리합니다.

## 한계와 다음 단계

- 현재는 손가락 굽힘 관절만 매핑합니다. 손가락 벌림(abduction)과 엄지 보정은 다음 단계입니다.
- 시뮬레이션 자세(kinematics)만 반영하고, 물체 접촉과 힘 제어는 아직 다루지 않습니다.
- ROS 2(Jazzy) + `tesollo_ros2` 연동으로 옮길 예정입니다.

## 참고

- [Tesollo ROS 2 packages](https://github.com/tesollodelto/tesollo_ros2), [tesollo_model](https://github.com/tesollodelto/tesollo_model)
- [MediaPipe Hand Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker)
- [MuJoCo Documentation](https://mujoco.readthedocs.io)
