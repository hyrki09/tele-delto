from glob import glob

from setuptools import find_packages, setup

package_name = "tele_delto_ros"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        # ROS 2가 이 패키지를 찾을 수 있게 등록하는 표시 파일
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        # ros2 launch tele_delto_ros ... 로 실행할 수 있게 launch 파일 설치
        ("share/" + package_name + "/launch", glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    description="Webcam hand angles over UDP to /hand_target for the TESOLLO DG-5F",
    license="MIT",
    entry_points={
        # ros2 run tele_delto_ros udp_to_hand_target  →  udp_to_hand_target.py 의 main()
        "console_scripts": [
            "udp_to_hand_target = tele_delto_ros.udp_to_hand_target:main",
        ],
    },
)
