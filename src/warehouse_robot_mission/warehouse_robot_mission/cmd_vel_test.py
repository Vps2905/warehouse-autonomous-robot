import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist


class OfficeRouteDemo(Node):
    def __init__(self):
        super().__init__('office_route_demo')
        self.pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.timer = self.create_timer(0.5, self.run_route)

        self.step = 0
        self.count = 0
        self.get_logger().info('Full office patrol started')

    def send_cmd(self, linear=0.0, angular=0.0):
        msg = Twist()
        msg.linear.x = linear
        msg.angular.z = angular
        self.pub.publish(msg)

    def advance(self, text):
        self.step += 1
        self.count = 0
        self.get_logger().info(text)

    def run_route(self):
        # 0: leave home
        if self.step == 0:
            self.send_cmd(0.35, 0.0)
            self.count += 1
            if self.count >= 10:
                self.advance('Turn left toward upper corridor')

        # 1: turn left
        elif self.step == 1:
            self.send_cmd(0.0, 0.60)
            self.count += 1
            if self.count >= 5:
                self.advance('Move through left side of office')

        # 2: move up left side
        elif self.step == 2:
            self.send_cmd(0.35, 0.0)
            self.count += 1
            if self.count >= 10:
                self.advance('Turn right across top side')

        # 3: turn right
        elif self.step == 3:
            self.send_cmd(0.0, -0.60)
            self.count += 1
            if self.count >= 5:
                self.advance('Cross upper office area')

        # 4: move across top
        elif self.step == 4:
            self.send_cmd(0.35, 0.0)
            self.count += 1
            if self.count >= 14:
                self.advance('Turn right down right side')

        # 5: turn right
        elif self.step == 5:
            self.send_cmd(0.0, -0.60)
            self.count += 1
            if self.count >= 5:
                self.advance('Move down right side')

        # 6: move down right side
        elif self.step == 6:
            self.send_cmd(0.35, 0.0)
            self.count += 1
            if self.count >= 12:
                self.advance('Turn right along bottom lane')

        # 7: turn right
        elif self.step == 7:
            self.send_cmd(0.0, -0.60)
            self.count += 1
            if self.count >= 5:
                self.advance('Move across bottom toward home side')

        # 8: move across bottom
        elif self.step == 8:
            self.send_cmd(0.35, 0.0)
            self.count += 1
            if self.count >= 10:
                self.advance('Turn left into home zone')

        # 9: turn left
        elif self.step == 9:
            self.send_cmd(0.0, 0.60)
            self.count += 1
            if self.count >= 5:
                self.advance('Final move into home')

        # 10: final move into home
        elif self.step == 10:
            self.send_cmd(0.20, 0.0)
            self.count += 1
            if self.count >= 4:
                self.advance('Reached home position')

        # 11: stop
        else:
            self.send_cmd(0.0, 0.0)

def main(args=None):
    rclpy.init(args=args)
    node = OfficeRouteDemo()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.send_cmd(0.0, 0.0)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()

