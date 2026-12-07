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
| `make inspect MODEL=경로` | 로봇 손 모델의 관절 목록 출력 |
| `make view MODEL=경로` | 로봇 손 3D 창에서 손가락 움직이기 (mjpython) |
| `make teleop MODEL=경로` | **터미널 2개 필요**: 이 명령 + 다른 터미널에서 `make send` |

## 테솔로 모델 받기

```bash
git clone https://github.com/tesollodelto/tesollo_model.git ../tesollo_model
find ../tesollo_model -iname "*dg5f*" \( -name "*.xml" -o -name "*.urdf" \)
```
찾은 파일 경로를 `MODEL=`에 넣으세요. MuJoCo는 MJCF(.xml)와 URDF(.urdf)를 모두 읽을 수 있어요.
URDF가 메시 파일(.stl 등)을 못 찾는다는 에러가 나면, 그 에러 메시지를 그대로 기록해 두세요. 해결 과정 자체가 개발 일지의 좋은 소재예요.

## 4단계 연결 (텔레오퍼레이션)

```bash
cp config/joint_map.example.json config/joint_map.json
make inspect MODEL=...            # 관절 이름 확인 → joint_map.json 의 FILL_ME_* 를 실제 이름으로
# 터미널 1
make teleop MODEL=...
# 터미널 2
make send
```
종료할 때 터미널 1에 `전송 지연 중앙값 / p95`가 출력돼요. README 결과 표에 쓰세요.

## 자주 막히는 문제

- **카메라가 안 열림**: 시스템 설정 > 개인정보 보호 및 보안 > 카메라 > 터미널(또는 VS Code) 켜기
- **MuJoCo 창이 안 뜨거나 에러**: macOS에서는 `python`이 아니라 `mjpython`으로 실행해야 함 (Makefile은 이미 그렇게 되어 있음)
- **로봇이 반대로 굽음**: `joint_map.json`에서 그 관절의 `gain`을 음수로
- **MediaPipe 설치 실패**: `python3 --version` 확인. 3.11~3.13이 아니면 Homebrew로 `brew install python@3.12`
