# Mac 설치 가이드

## 한 번에 설치

```bash
cd tele-delto
make setup        # = bash scripts/setup_mac.sh
source .venv/bin/activate
```

`make`가 없다고 나오면 `xcode-select --install`로 개발자 도구를 먼저 설치하세요.

## 각 단계 실행

| 명령 | 하는 일 |
|---|---|
| `make test` | 단위 테스트 (웹캠 불필요) |
| `make demo` | 웹캠 손 추적 (`q` 종료, `s` 스크린샷) |
| `make record` | 손 추적 + `data/run.csv`에 기록 |
| `make analyze` | `data/run.csv` 분석 → 그래프 `data/run.png` |
| `make inspect` | 로봇 손 모델의 관절 목록 출력 |
| `make view` | 로봇 손 3D 창에서 손가락 움직이기 (mjpython) |
| `make teleop` | **터미널 2개 필요**: 이 명령 + 다른 터미널에서 `make send` |

## 테솔로 모델 받기

```bash
make model      # 프로젝트 폴더 옆에 ../tesollo_model 생성 (이미 있으면 최신으로 업데이트)
make inspect    # 기본값: DG-5F 오른손 MuJoCo 모델 (../tesollo_model/dg5f/dg5f_right.xml)
```
다른 모델을 쓰려면 `MODEL=`로 지정하세요. 예: `make view MODEL=../tesollo_model/dg5fs/dg5fs_right.xml` (신제품 DG-5F-S)

## 4단계 연결 (텔레오퍼레이션)

DG-5F 오른손용 매핑(`config/joint_map.dg5f_right.json`)이 이미 들어 있어요.
```bash
# 터미널 1
make teleop
# 터미널 2
make send
```
엄지와 새끼 매핑은 출발점일 뿐이에요. 직접 움직여 보면서 `gain`/`offset`을 튜닝하고, 그 과정을 DEVLOG에 남기세요.
종료할 때 터미널 1에 `전송 지연 중앙값 / p95`가 출력돼요. README 결과 표에 쓰세요.

## 자주 막히는 문제

- **카메라가 안 열림**: 시스템 설정 > 개인정보 보호 및 보안 > 카메라 > 터미널(또는 VS Code) 켜기
- **MuJoCo 창이 안 뜨거나 에러**: macOS에서는 `python`이 아니라 `mjpython`으로 실행해야 함 (Makefile은 이미 그렇게 되어 있음)
- **로봇이 반대로 굽음**: `config/joint_map.dg5f_right.json`에서 그 관절의 `gain`을 음수로
- **MediaPipe 설치 실패**: `python3 --version` 확인. 3.11~3.13이 아니면 Homebrew로 `brew install python@3.12`
