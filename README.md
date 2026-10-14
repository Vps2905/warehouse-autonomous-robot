# Vijay P S — Robotics & AI Project Collection

[Live portfolio](https://vijaypsportfolio.vercel.app/) · [LinkedIn](https://www.linkedin.com/in/vijay-ps-362a66298/) · [GitHub](https://github.com/Vps2905) · psvijay618@gmail.com

This repository preserves my existing warehouse ROS2 robot workspace and collects public demonstrations related to my robotics/AI work. The [project index](docs/PROJECT_INDEX.md) explains which code is original repository source, restored saved source, or a new reference reconstruction. The historical hardware and client deployments are separate from these public demos.

## Start with a runnable demo

| Project | What to run | Scope |
|---|---|---|
| [Vision inspection](portfolio_projects/vision_inspection/) | `python3 demo.py --frames 30` or `python3 web_demo.py` inside its folder | Synthetic camera/PLC, real segmentation, fault latch, logs and local factory viewer |
| [RobotTrace](portfolio_projects/robottrace/) | Install its requirements, then `python3 run_demo.py` | Restored synthetic data-triage prototype, COCO export and HTML report |
| [Traffic vision](portfolio_projects/traffic_vision/) | `python3 demo.py` | New reference replay, idempotent events and human-review packet; optional YOLO/RTSP adapter |
| [Desk assistant / voice](portfolio_projects/desk_assistant/) | `python3 demo.py` and `python3 local_voice.py --mock` | New supervisor reference, optional ROS2/Nav2 and local model adapters |

[Validation evidence](docs/VALIDATION.md) lists what was actually executed. ROS2/Gazebo, Arduino flashing and live-model inference are not claimed as tested in this restoration run.

## Existing warehouse robot workspace

The `src/` workspace includes robot geometry, a Gazebo warehouse world, differential drive and LiDAR simulation, Nav2 parameters, SLAM bringup, and patrol/delivery/perception nodes. The public repairs remove a machine-specific map path, declare runtime package dependencies and add simulated-clock transport.

Target the modern Gazebo/`ros_gz` stack shown in the source (ROS2 Jazzy with compatible Gazebo packages). This differs from the Gazebo Classic arm repository.

```bash
git clone https://github.com/Vps2905/warehouse-autonomous-robot.git
cd warehouse-autonomous-robot
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
ros2 launch warehouse_robot_gazebo slam.launch.py
```

Drive the simulated robot while mapping, then save a map using `nav2_map_server`. Stop the mapping launch before starting navigation; the navigation launch starts its own simulation:

```bash
ros2 run nav2_map_server map_saver_cli -f "$PWD/warehouse_map"
# After stopping the mapping launch:
ros2 launch warehouse_robot_gazebo nav.launch.py map:="$PWD/warehouse_map.yaml"
# From a second sourced terminal:
ros2 run warehouse_robot_mission patrol_mission
```

Configure `zone_manager.py` coordinates to the map before running a mission. The optional YOLO node requires a camera publisher and model dependencies; the included robot description does not itself provide an RGB camera. Verify `/clock`, `/scan`, `/odom` and the `map → odom → base_footprint → base_link → lidar_link` TF chain before commanding navigation.

## Recruiter overview

My current résumé describes work on autonomous rovers and cobots, LiDAR/IMU/depth-camera integration, traffic vision, a desk-assistant robot and industrial robot programming. Public source is provided only where it is available or clearly reconstructed. No customer data, police footage, confidential employer source or company-supplied assessment starter is included in this update. Some implementation/documentation work used AI development tools; I review and explain the resulting code.
