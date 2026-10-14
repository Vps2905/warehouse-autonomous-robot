#!/usr/bin/env python3
import math
import time

import rclpy
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult

from warehouse_robot_mission.zone_manager import HOME, PATROL_POINTS


def yaw_to_quaternion(yaw: float):
    qz = math.sin(yaw / 2.0)
    qw = math.cos(yaw / 2.0)
    return qz, qw


def make_pose(navigator: BasicNavigator, x: float, y: float, yaw: float = 0.0) -> PoseStamped:
    pose = PoseStamped()
    pose.header.frame_id = 'map'
    pose.header.stamp = navigator.get_clock().now().to_msg()
    pose.pose.position.x = float(x)
    pose.pose.position.y = float(y)
    pose.pose.position.z = 0.0
    qz, qw = yaw_to_quaternion(yaw)
    pose.pose.orientation.z = qz
    pose.pose.orientation.w = qw
    return pose


def main():
    rclpy.init()
    navigator = BasicNavigator()

    home_pose = make_pose(navigator, HOME[0], HOME[1], HOME[2])

    print("[INFO] Setting initial HOME pose")
    navigator.setInitialPose(home_pose)

    print("[INFO] Waiting for Nav2 to become active")
    navigator.waitUntilNav2Active(localizer='amcl')
    print("[INFO] Nav2 is active")

    waypoints = [make_pose(navigator, x, y, yaw) for x, y, yaw in PATROL_POINTS]

    print(f"[INFO] Starting patrol with {len(waypoints)} waypoints")
    navigator.followWaypoints(waypoints)

    last_index = -1
    start_time = time.time()

    while not navigator.isTaskComplete():
        feedback = navigator.getFeedback()
        if feedback:
            current_index = getattr(feedback, 'current_waypoint', -1)
            if current_index != last_index:
                print(f"[INFO] Moving to waypoint index: {current_index}")
                last_index = current_index

        elapsed = time.time() - start_time
        if int(elapsed) % 5 == 0:
            print(f"[INFO] Patrol running for {elapsed:.1f} sec")
        time.sleep(0.5)

    result = navigator.getResult()

    if result == TaskResult.SUCCEEDED:
        print("[INFO] Patrol completed successfully")
    elif result == TaskResult.CANCELED:
        print("[WARN] Patrol was canceled")
        navigator.lifecycleShutdown()
        rclpy.shutdown()
        return
    else:
        print("[ERROR] Patrol failed")
        navigator.lifecycleShutdown()
        rclpy.shutdown()
        return

    print("[INFO] Returning to HOME")
    navigator.goToPose(home_pose)

    return_start = time.time()
    while not navigator.isTaskComplete():
        elapsed = time.time() - return_start
        if int(elapsed) % 5 == 0:
            print(f"[INFO] Returning home... {elapsed:.1f} sec")
        time.sleep(0.5)

    result = navigator.getResult()

    if result == TaskResult.SUCCEEDED:
        print("[INFO] Returned to HOME successfully")
    elif result == TaskResult.CANCELED:
        print("[WARN] Return to HOME canceled")
    else:
        print("[ERROR] Failed to return HOME")

    total_time = time.time() - start_time
    print(f"[INFO] Mission complete in {total_time:.1f} sec")

    navigator.lifecycleShutdown()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

