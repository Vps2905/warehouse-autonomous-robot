from setuptools import setup
from glob import glob
import os

package_name = 'warehouse_robot_mission'

setup(
    name=package_name,
    version='0.0.1',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Vijay',
    maintainer_email='psvijay618@gmail.com',
    description='Warehouse patrol and delivery mission package',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'patrol_mission = warehouse_robot_mission.patrol_mission:main',
            'yolo_detector_node = warehouse_robot_mission.yolo_detector_node:main',
            'delivery_mission = warehouse_robot_mission.delivery_mission:main',
        ],
    },
)

