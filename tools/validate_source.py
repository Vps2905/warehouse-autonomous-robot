"""Validate portable package resources and syntax without pretending to run ROS."""
import ast
from pathlib import Path
import xml.etree.ElementTree as ET
import yaml
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT/'src').rglob('*.py'):ast.parse(p.read_text(),filename=str(p))
for p in (ROOT/'src').rglob('package.xml'):
    root=ET.parse(p).getroot();assert root.find('name') is not None
    assert root.find('buildtool_depend') is not None,p
for p in list((ROOT/'src').rglob('*.xacro'))+list((ROOT/'src').rglob('*.world')):ET.parse(p)
params=yaml.safe_load((ROOT/'src/warehouse_robot_gazebo/config/nav2_params.yaml').read_text())
assert params['map_server']['ros__parameters']['yaml_filename']==''
assert params['amcl']['ros__parameters']['base_frame_id']=='base_footprint'
launch=(ROOT/'src/warehouse_robot_gazebo/launch/nav.launch.py').read_text()
assert 'DeclareLaunchArgument' in launch and '/home/' not in launch
assert '/clock@rosgraph_msgs/msg/Clock' in (ROOT/'src/warehouse_robot_gazebo/launch/sim.launch.py').read_text()
print('ROS source/resource checks passed; ROS runtime execution is a separate check.')
