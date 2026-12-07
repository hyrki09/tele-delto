# 로드맵 (포트폴리오 범위)

체크박스를 하나씩 채우면서 진행하세요. **Level 1만 끝나도 지원할 수 있어요.**

## Level 1: 최소 완성 — 목표 1주 (이 단계 끝나면 바로 지원)

- [ ] 환경 준비: `make setup` → 테스트 14개 통과
- [ ] `make demo`: 주먹 쥐기와 펴기에 따라 검지 각도가 바뀌는 것 확인
- [ ] `make record` → `make analyze`: 떨림 감소율과 지연 그래프 생성
- [ ] `tesollo_model` 받아서 `make inspect MODEL=...`로 DG-5F 관절 목록 확인
- [ ] `config/joint_map.json` 작성 (검지 → 나머지 손가락 순서로)
- [ ] `make teleop MODEL=...`: **내 손을 따라 움직이는 로봇 손** 확인
- [ ] 데모 GIF 녹화 → `assets/demo.gif` → README 맨 위에 넣기
- [ ] README의 "결과" 표 채우기
- [ ] GitHub에 공개 (Public) + CI 배지가 초록색인지 확인

## Level 2: 강화 — 목표 +2~3주

- [ ] α 값(0.1 / 0.3 / 0.6)별로 떨림과 지연 트레이드오프 실험 → `docs/RESULTS.md`에 표와 그래프로 정리
- [ ] 손가락 벌림(abduction) 각도 계산 추가 (손바닥 평면에 대한 투영과 외적 사용)
- [ ] 엄지 매핑 보정 (gain, offset 튜닝 과정 기록)
- [ ] 각도 노이즈를 줄이는 다른 필터 비교 (EMA vs One Euro Filter)
- [ ] Ubuntu 24.04 ARM 가상머신(UTM) + ROS 2 Jazzy 설치
- [ ] `retarget/`를 ROS 2 노드로 감싸서 `tesollo_ros2` mock + RViz와 연결
- [ ] rosbag2로 기록 → `analyze.py`로 같은 지표 분석

## Level 3: 차별화 — 여유가 있을 때

- [ ] 핵심 계산(`core.py`)을 C++로 다시 작성 + GoogleTest + Python 버전과 속도 비교
- [ ] Docker로 한 줄 실행 환경 만들기
- [ ] MuJoCo에서 물체 잡기 (접촉, 액추에이터 사용)
- [ ] 기록한 시연 데이터로 간단한 모방학습(Behavior Cloning) 실험

## 범위 밖 (하지 말 것)

- 실물 하드웨어 제어 — 장비가 없으니 "시뮬레이션 기반"이라고 정확히 표기하기
- 강화학습을 처음부터 구현하기 — 시간 대비 효과가 낮음
- Isaac Sim — Mac에서 돌아가지 않음
- 웹 대시보드 꾸미기 — 웹 개발 실력은 이미 다른 데서 보여줄 수 있음
