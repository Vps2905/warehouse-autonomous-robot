from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='warehouse_robot_mission',
            executable='yolo_detector_node',
            output='screen'
        ),
        Node(
            package='warehouse_robot_mission',
            executable='delivery_mission',
            output='screen'
        ),
    ])

