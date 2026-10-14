"""Optional ROS2 adapter; the tested core remains independent of ROS2.

Run on a ROS2 machine after installing this project as a package. The node
publishes a JSON status message; production code would use typed custom msgs.
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

try:
    import rclpy
    from rclpy.node import Node
    from std_msgs.msg import String
except ImportError as exc:  # pragma: no cover - ROS2 is optional in CI/demo host
    raise SystemExit("ROS2/rclpy is not installed; run demo.py for standalone mode") from exc

from demo import build_pipeline


class InspectionNode(Node):
    def __init__(self) -> None:
        super().__init__("vision_guided_inspection")
        root = Path(__file__).resolve().parent
        config = yaml.safe_load((root / "config.yaml").read_text(encoding="utf-8"))
        self.pipeline = build_pipeline(config, root / "evidence_ros2")
        self.publisher = self.create_publisher(String, "/inspection/status", 10)
        self.frame_id = 0
        self.timer = self.create_timer(0.1, self.tick)

    def tick(self) -> None:
        self.pipeline.process_frame(self.frame_id)
        message = String()
        message.data = json.dumps(
            {
                "frame_id": self.frame_id,
                "state": self.pipeline.state.value,
                "metrics": self.pipeline.metrics,
            }
        )
        self.publisher.publish(message)
        self.frame_id += 1


def main() -> None:
    rclpy.init()
    node = InspectionNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()

