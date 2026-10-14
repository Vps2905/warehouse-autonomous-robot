"""Optional ROS2/Nav2 transport. Run only on a configured simulation robot."""
import json,math,time
from core import Assistant
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from std_msgs.msg import String
from sensor_msgs.msg import Range
from nav2_msgs.action import NavigateToPose
class AssistantNode(Node):
    def __init__(self):
        super().__init__('desk_assistant_reference');self.bot=Assistant();self.handle=None;self.generation=0;self.range_time=None
        self.client=ActionClient(self,NavigateToPose,'navigate_to_pose')
        self.pub=self.create_publisher(String,'assistant/status',10)
        self.create_subscription(String,'assistant/command',self.command,10)
        self.create_subscription(Range,'range',self.range,10)
        self.create_timer(.2,self.watchdog)
    def publish(self,result):msg=String();msg.data=json.dumps(result);self.pub.publish(msg)
    def cancel(self):
        self.generation+=1
        if self.handle:self.handle.cancel_goal_async();self.handle=None
    def range(self,msg):
        self.range_time=time.monotonic();result=self.bot.range_update(msg.range)
        if result['operation']=='cancel':self.cancel()
        self.publish(result)
    def watchdog(self):
        if self.range_time is None or time.monotonic()-self.range_time>1.:
            result=self.bot.range_update(None)
            if result['operation']=='cancel':self.cancel();self.publish(result)
    def command(self,msg):
        if self.range_time is None or time.monotonic()-self.range_time>1.:
            supervision=self.bot.range_update(None)
            if supervision['operation']=='cancel':self.cancel()
        result=self.bot.command(msg.data);self.publish(result)
        if result['operation']=='cancel':self.cancel();return
        if result['operation']!='navigate':return
        if not self.client.server_is_ready():self.bot.finished(False);self.publish({'operation':'reject','reason':'Nav2 action server unavailable'});return
        spec=result['goal'];goal=NavigateToPose.Goal();goal.pose.header.frame_id='map';goal.pose.header.stamp=self.get_clock().now().to_msg();goal.pose.pose.position.x=spec['x'];goal.pose.pose.position.y=spec['y'];goal.pose.pose.orientation.z=math.sin(spec['yaw']/2);goal.pose.pose.orientation.w=math.cos(spec['yaw']/2)
        generation=self.generation;future=self.client.send_goal_async(goal)
        def accepted(f):
            handle=f.result()
            if generation!=self.generation:
                if handle.accepted:handle.cancel_goal_async()
                return
            if not handle.accepted:self.bot.finished(False);return
            self.handle=handle
            def finished(g):
                if generation==self.generation:self.bot.finished(g.result().status==4);self.handle=None;self.publish(self.bot.command('status'))
            handle.get_result_async().add_done_callback(finished)
        future.add_done_callback(accepted)
def main():
    rclpy.init();node=AssistantNode()
    try:rclpy.spin(node)
    finally:node.cancel();node.destroy_node();rclpy.shutdown()
if __name__=='__main__':main()
