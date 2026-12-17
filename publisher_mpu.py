import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Vector3
import serial

class MpuPublisher(Node):
    def __init__(self):
        super().__init__('mpu_publisher')
        self.publisher_ = self.create_publisher(Vector3, 'patient_posture', 10)
        self.serial_port = serial.Serial('/dev/ttyUSB0', 115200, timeout=1)
        self.timer = self.create_timer(0.2, self.publish_data)

    def publish_data(self):
        if self.serial_port.in_waiting > 0:
            try:
                line = self.serial_port.readline().decode('utf-8').strip()
                parts = line.split(',')
                if len(parts) == 2:
                    msg = Vector3()
                    msg.x = float(parts[0])
                    msg.y = float(parts[1])
                    msg.z = 0.0
                    self.publisher_.publish(msg)
                    self.get_logger().info(f'Publishing -> Pitch: {msg.x:.1f}° | Roll: {msg.y:.1f}°')
            except ValueError:
                pass

def main(args=None):
    rclpy.init(args=args)
    node = MpuPublisher()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
