from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    pkg_gazebo = get_package_share_directory('warehouse_robot_gazebo')
    pkg_nav2 = get_package_share_directory('nav2_bringup')

    params_file = os.path.join(pkg_gazebo, 'config', 'nav2_params.yaml')
    map_file = '/home/psvij/delivery_robot_ws/office_map.yaml'

    sim_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_gazebo, 'launch', 'sim.launch.py')
        )
    )

    nav2_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_nav2, 'launch', 'bringup_launch.py')
        ),
        launch_arguments={
            'map': map_file,
            'use_sim_time': 'true',
            'params_file': params_file
        }.items()
    )

    return LaunchDescription([
        sim_launch,
        nav2_launch
    ])
