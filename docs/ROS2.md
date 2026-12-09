# ROS 2 연동 가이드 (Level 2)

Mac 웹캠에서 계산한 손가락 각도를 Ubuntu 가상머신의 ROS 2로 보내서, 테솔로 공식 드라이버(mock)의 DG-5F를 움직여요.
테솔로 튜토리얼에서 `fake_target`이 하던 자리를 `udp_to_hand_target` 노드로 대체하는 구조예요.

```
[Mac]  webcam_demo.py ──UDP──▶ [VM] udp_to_hand_target ──/hand_target──▶ hand_command_bridge ──▶ dg5f_right_controller (mock) ──▶ RViz
```

## 준비물 (이미 끝낸 것)

- Ubuntu 24.04 가상머신 + ROS 2 Jazzy
- 테솔로 드라이버 `~/ros2_ws` (dg5f_driver, dg5f_description)
- 테솔로 튜토리얼 `~/tesollo_ros2_tutorial_example/tesollo_ros2_tutorial_ws` (dg5f_tutorial)

## 1. VM에 내 저장소 받기

```bash
cd ~
git clone https://github.com/hyrki09/tele-delto.git
```
`retarget/` 코드와 `config/joint_map.dg5f_right.ros.json`을 노드가 그대로 재사용해요.

## 2. 4층 작업 공간 만들고 빌드

```bash
mkdir -p ~/tele_delto_ws/src
ln -s ~/tele-delto/ros2/tele_delto_ros ~/tele_delto_ws/src/tele_delto_ros   # 저장소의 패키지를 링크로 연결
cd ~/tele_delto_ws
colcon build --symlink-install       # 반드시 --symlink-install (노드가 저장소 위치를 찾는 데 필요)
source install/setup.bash
echo 'source ~/tele_delto_ws/install/setup.bash' >> ~/.bashrc
```
확인: `ros2 pkg list | grep tele_delto` → `tele_delto_ros`

## 3. 먼저 웹캠 없이 시험 (VM 안에서만)

| 터미널 | 명령 |
|---|---|
| 1 | `ros2 launch dg5f_driver dg5f_right_mock.launch.py` |
| 2 | `rviz2 -d ~/dg5f_mock.rviz` (RobotModel의 Description Topic = `/dg5f_right/robot_description`) |
| 3 | `ros2 launch tele_delto_ros tele_delto_bridge.launch.py` |
| 4 | `python3 ~/tele-delto/scripts/send_fake_angles.py` |

RViz에서 검지~새끼가 4초 주기로 굽었다 펴지면 성공. 터미널 3에 `최근 5초: 30.0 Hz 발행`이 보여요.

## 4. Mac 웹캠으로 연결

VM의 IP 확인 (보통 `192.168.64.x`):
```bash
hostname -I
```
Mac에서 (터미널 4의 가짜 송신기는 끄고):
```bash
cd ~/Developer/tesollo/tele-delto && source .venv/bin/activate
.venv/bin/python webcam_demo.py --udp 192.168.64.X:9870
```

## 확인과 디버깅

```bash
ros2 topic echo /hand_target      # 내 노드가 보내는 목표 각도
ros2 topic hz /hand_target        # 몇 Hz로 나가는지
ros2 topic info /hand_target      # 발행자 1(udp_to_hand_target), 구독자 1(bridge)
rqt_graph                         # 노드 연결 그림 (포트폴리오 "변경 후" 캡처)
```

| 증상 | 확인할 것 |
|---|---|
| `아직 UDP 입력이 없어요` 경고 | IP 주소, Mac에서 `--udp` 옵션, VM 방화벽(`sudo ufw status`가 inactive인지) |
| `저장소를 찾지 못했어요` | `--symlink-install`로 빌드했는지. 아니면 `-p repo_root:=$HOME/tele-delto` |
| 브리지가 `target rejected: waiting for robot_description` | 터미널 1(mock)이 켜져 있는지 |
| 손이 느리게 따라옴 | 브리지 속도 제한(기본 2.0 rad/s, 실물 보호용). mock에서만 `max_velocity:=4.0`으로 비교 |
| 브리지가 `input timeout: holding last command` | 입력이 0.3초 끊김 → 마지막 자세 유지 (안전 기능, 정상) |
