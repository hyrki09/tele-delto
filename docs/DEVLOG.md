# 개발 일지

> 매일 5분만 쓰세요. 면접에서 "어려웠던 점은?"이라는 질문에 답할 재료가 여기서 나옵니다.
> 막혔던 에러 메시지는 그대로 복사해 두세요.

## 템플릿

### YYYY-MM-DD
- **한 일**:
- **막힌 점**:
- **해결 방법 / 배운 것**:
- **다음 할 일**:

---

### 2026-12-07
- **한 일**: 프로젝트 주제 결정 (웹캠 기반 DG-5F 원격조작), 테솔로 공개 자료 조사
  - tesollo_model(로봇 모델), tesollo_ros2(드라이버), tesollo_ros2_tutorial_example(튜토리얼) 확인
  - 튜토리얼의 `fake_target`이 "리타게팅 노드 대신 쓰는 테스트 입력"이라는 점을 발견 → 이 자리를 실제 입력으로 대체하는 것을 목표로 정함
- **다음 할 일**: Mac 개발 환경 설치

### 2026-12-08
- **한 일**
  - `make setup`으로 개발 환경 설치 완료 (Python 3.12, 테스트 16개 통과)
  - `make view`로 DG-5F 모델 확인 (관절 20개, 손가락 1번=엄지 ~ 5번=새끼)
  - `make demo`로 웹캠 손 추적 확인 (한 손, `num_hands=1`)
  - `make teleop` + `make send`로 **내 손을 따라 움직이는 로봇 손 완성**
  - GitHub 원격 저장소 연결
- **막힌 점 1: 패키지 설치 실패**
  - 증상: `installing backend dependencies for opencv-python did not run successfully`
  - 원인: opencv-python 최신 버전(5.1)에 Mac용 wheel이 없어서 pip가 소스 빌드를 시도함
  - 해결: pip에 `--prefer-binary` 옵션 추가, MediaPipe가 이미 OpenCV를 설치하므로 opencv-python 중복 제거
- **막힌 점 2: MediaPipe 실행 실패**
  - 증상: `libmediapipe.dylib (built for macOS 15.0 which is newer than running OS)`
  - 원인: MediaPipe 1.3.0은 설치 정보에는 macOS 11 이상이라고 적혀 있지만, 실제로는 macOS 15가 필요함
  - 해결: 버전별 실제 최소 macOS를 확인하고, setup 스크립트가 macOS 버전에 맞춰 MediaPipe 버전을 고르도록 수정 (macOS 14 → 1.2.3)
- **배운 것**
  - 손을 돌려도 로봇 손이 안 도는 이유: 각도를 뼈 사이의 상대 벡터로 계산해서 회전 불변 + 모델에 손목 관절이 없음
  - `make`는 Makefile에 등록된 명령을 실행하는 도구
  - `mj_forward`는 관절 각도로 마디 위치를 계산하는 정기구학 (시간은 흐르지 않음)
- **다음 할 일**: Ctrl+C 종료 처리 개선, 데모 GIF 녹화, make record/analyze