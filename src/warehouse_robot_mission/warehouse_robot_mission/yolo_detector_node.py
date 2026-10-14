#!/usr/bin/env python3
import os

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge
from ultralytics import YOLO


class YoloDetectorNode(Node):
    def __init__(self):
        super().__init__('yolo_detector_node')

        self.bridge = CvBridge()
        self.pub = self.create_publisher(String, '/detected_object', 10)

        self.image_topic = os.environ.get('WAREHOUSE_IMAGE_TOPIC', '/rgbd_camera/image')
        self.model_path = os.environ.get('YOLO_MODEL_PATH', 'yolov8n.pt')

        self.sub = self.create_subscription(Image, self.image_topic, self.image_cb, 10)
        self.model = YOLO(self.model_path)

        self.frame_skip = 5
        self.frame_count = 0

        self.get_logger().info('YOLO Detector Node started')
        self.get_logger().info(f'Image topic: {self.image_topic}')
        self.get_logger().info(f'Model: {self.model_path}')

    def image_cb(self, msg):
        self.frame_count += 1
        if self.frame_count % self.frame_skip != 0:
            return

        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            results = self.model(frame, verbose=False)

            names = []
            for r in results:
                if r.boxes is None:
                    continue
                for cls in r.boxes.cls:
                    cls_id = int(cls.item())
                    names.append(str(self.model.names[cls_id]))

            if names:
                out = String()
                out.data = ','.join(sorted(set(names)))
                self.pub.publish(out)
                self.get_logger().info(f'Detected: {out.data}')

        except Exception as e:
            self.get_logger().warn(f'Detection error: {e}')


def main(args=None):
    rclpy.init(args=args)
    node = YoloDetectorNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

