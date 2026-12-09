"""
테솔로 hand_command_bridge + 내 udp_to_hand_target 노드를 한 번에 실행해요.
(테솔로 튜토리얼의 "hand_bridge.launch.py + fake_target" 조합에서 fake_target 을 내 노드로 바꾼 것)

실행 전에 드라이버(mock)를 먼저 켜 두세요:
    ros2 launch dg5f_driver dg5f_right_mock.launch.py

실행:
    ros2 launch tele_delto_ros tele_delto_bridge.launch.py
    ros2 launch tele_delto_ros tele_delto_bridge.launch.py max_velocity:=4.0   # mock 에서만: 더 빠르게 따라오게
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("udp_addr", default_value="0.0.0.0:9870"),
        DeclareLaunchArgument("max_velocity", default_value="2.0",
                              description="브리지의 관절 속도 제한 [rad/s] (실물 손에서는 올리지 마세요)"),

        # 테솔로 튜토리얼의 브리지 launch 를 그대로 포함 (코드를 복사하지 않고 재사용)
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                PathJoinSubstitution([FindPackageShare("dg5f_tutorial"), "launch", "hand_bridge.launch.py"])),
            launch_arguments={"max_velocity": LaunchConfiguration("max_velocity")}.items(),
        ),

        Node(package="tele_delto_ros", executable="udp_to_hand_target",
             parameters=[{"udp_addr": LaunchConfiguration("udp_addr")}], output="screen"),
    ])
