from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package='warehouse_robot_mission',
            executable='mission_controller',
            name='mission_controller',
            output='screen'
        ),
        Node(
            package='warehouse_robot_mission',
            executable='zone_manager',
            name='zone_manager',
            output='screen'
        ),
    ])

