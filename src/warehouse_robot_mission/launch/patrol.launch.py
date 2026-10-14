from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='warehouse_robot_mission',
            executable='patrol_mission',
            output='screen'
        )
    ])

