import rclpy
from rclpy.node import Node


class MissionController(Node):
    def __init__(self):
        super().__init__('mission_controller')
        self.timer = self.create_timer(2.0, self.timer_callback)
        self.get_logger().info('Mission Controller started')

    def timer_callback(self):
        self.get_logger().info('Robot mission loop running...')


def main(args=None):
    rclpy.init(args=args)
    node = MissionController()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

