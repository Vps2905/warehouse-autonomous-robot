import math
import time

import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node

from geometry_msgs.msg import PoseStamped, Quaternion
from nav2_msgs.action import NavigateToPose
from tf_transformations import quaternion_from_euler


class OfficeNavMission(Node):
    def __init__(self):
        super().__init__('office_nav_mission')
        self.client = ActionClient(self, NavigateToPose, 'navigate_to_pose')

        self.goals = [
            ('reception',   -4.5,  2.5,  0.0),
            ('meeting',      4.0,  2.5,  0.0),
            ('workstation',  4.0, -2.0, -1.57),
            ('home_dock',   -5.5, -4.0,  3.14),
        ]

    def make_goal(self, x, y, yaw):
        goal = NavigateToPose.Goal()
        pose = PoseStamped()
        pose.header.frame_id = 'map'
        pose.header.stamp = self.get_clock().now().to_msg()

        pose.pose.position.x = x
        pose.pose.position.y = y
        pose.pose.position.z = 0.0

        q = quaternion_from_euler(0.0, 0.0, yaw)
        pose.pose.orientation = Quaternion(x=q[0], y=q[1], z=q[2], w=q[3])

        goal.pose = pose
        return goal

    def run(self):
        self.get_logger().info('Waiting for Nav2 action server...')
        self.client.wait_for_server()

        for name, x, y, yaw in self.goals:
            self.get_logger().info(f'Navigating to {name}: ({x}, {y}, {yaw})')
            goal_msg = self.make_goal(x, y, yaw)

            send_goal_future = self.client.send_goal_async(goal_msg)
            rclpy.spin_until_future_complete(self, send_goal_future)
            goal_handle = send_goal_future.result()

            if not goal_handle.accepted:
                self.get_logger().error(f'Goal rejected: {name}')
                return

            result_future = goal_handle.get_result_async()
            rclpy.spin_until_future_complete(self, result_future)
            result = result_future.result()

            self.get_logger().info(f'Reached {name}')
            time.sleep(2)

        self.get_logger().info('Mission complete: returned to home dock')


def main(args=None):
    rclpy.init(args=args)
    node = OfficeNavMission()
    try:
        node.run()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

