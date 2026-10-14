import rclpy
from rclpy.node import Node


class VoiceCommandNode(Node):
    def __init__(self):
        super().__init__('voice_command_node')
        self.get_logger().info('Voice Command Node started')


def main(args=None):
    rclpy.init(args=args)
    node = VoiceCommandNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

