import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Vector3

class PostureSubscriber(Node):
    def __init__(self):
        super().__init__('posture_subscriber')
        self.subscription = self.create_subscription(
            Vector3,
            'patient_posture',
            self.listener_callback,
            10)

    def listener_callback(self, msg):
        pitch = msg.x
        roll = msg.y

        if abs(roll) > 45.0 or abs(pitch) > 45.0:
            status = "PERINGATAN: KEMIRINGAN EKSTREM / RISIKO JATUH! (Buzzer ON)"
        elif roll > 20.0:
            status = "Miring ke Kanan"
        elif roll < -20.0:
            status = "Miring ke Kiri"
        elif pitch > 20.0:
            status = "Membungkuk / Miring Depan"
        elif pitch < -20.0:
            status = "Bersandar / Miring Belakang"
        else:
            status = "Postur Normal (Tegak/Stabil)"

        self.get_logger().info(f'[Pitch: {pitch:5.1f}° | Roll: {roll:5.1f}°] -> Status: {status}')

def main(args=None):
    rclpy.init(args=args)
    node = PostureSubscriber()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
