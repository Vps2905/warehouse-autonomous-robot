#!/usr/bin/env python3
import math
import time
import threading

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped
from std_msgs.msg import String
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult

from warehouse_robot_mission.zone_manager import HOME, PICKUP_ZONE, DELIVERY_ZONES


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


class DeliveryMissionNode(Node):
    def __init__(self):
        super().__init__('delivery_mission_node')

        self.navigator = BasicNavigator()
        self.status_pub = self.create_publisher(String, '/delivery_status', 10)
        self.cmd_sub = self.create_subscription(String, '/delivery_command', self.command_cb, 10)
        self.detect_sub = self.create_subscription(String, '/detected_object', self.detect_cb, 10)

        self.last_detection = ''
        self.busy = False

        self.get_logger().info('Delivery mission node started')
        self.get_logger().info('Waiting for Nav2 to become active')
        self.navigator.waitUntilNav2Active(localizer='amcl')
        self.get_logger().info('Nav2 is active')

    def publish_status(self, text: str):
        msg = String()
        msg.data = text
        self.status_pub.publish(msg)
        self.get_logger().info(text)

    def detect_cb(self, msg: String):
        self.last_detection = msg.data

    def go_pose(self, pose: PoseStamped, label: str) -> bool:
        self.publish_status(f'Navigating to {label}')
        self.navigator.goToPose(pose)

        while not self.navigator.isTaskComplete():
            time.sleep(0.3)

        result = self.navigator.getResult()
        if result == TaskResult.SUCCEEDED:
            self.publish_status(f'Reached {label}')
            return True
        elif result == TaskResult.CANCELED:
            self.publish_status(f'Navigation to {label} canceled')
            return False
        else:
            self.publish_status(f'Navigation to {label} failed')
            return False

    def command_cb(self, msg: String):
        target = msg.data.strip().lower()

        if target not in DELIVERY_ZONES:
            self.publish_status(f'Unknown target zone: {target}')
            return

        if self.busy:
            self.publish_status('Robot is busy')
            return

        self.busy = True
        threading.Thread(target=self.run_delivery, args=(target,), daemon=True).start()

    def run_delivery(self, target: str):
        try:
            home_pose = make_pose(self.navigator, HOME[0], HOME[1], HOME[2])
            pickup_pose = make_pose(self.navigator, PICKUP_ZONE[0], PICKUP_ZONE[1], PICKUP_ZONE[2])

            dx, dy, dyaw = DELIVERY_ZONES[target]
            delivery_pose = make_pose(self.navigator, dx, dy, dyaw)

            self.publish_status('Mission started')

            if not self.go_pose(pickup_pose, 'pickup zone'):
                self.publish_status('Mission aborted at pickup stage')
                return

            self.publish_status('Simulating package pickup')
            time.sleep(2)

            if self.last_detection:
                self.publish_status(f'Latest detected objects: {self.last_detection}')

            if not self.go_pose(delivery_pose, target):
                self.publish_status('Mission aborted at delivery stage')
                return

            self.publish_status(f'Simulating package drop at {target}')
            time.sleep(2)

            if not self.go_pose(home_pose, 'home'):
                self.publish_status('Return home failed')
                return

            self.publish_status('Delivery mission complete')

        finally:
            self.busy = False


def main(args=None):
    rclpy.init(args=args)
    node = DeliveryMissionNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

