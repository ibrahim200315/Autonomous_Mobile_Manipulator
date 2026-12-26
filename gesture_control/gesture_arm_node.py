import socket

import rclpy
from builtin_interfaces.msg import Duration
from rclpy.node import Node
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

# ---- Settings (change them here) ----
UDP_PORT = 5005
PUBLISH_HZ = 10
SMOOTHING = 0.1        # 0 to 1: smaller = smoother but slower
MOVE_TIME_S = 0.5      # time given to the arm to reach each new target
RB_RANGE = 0.6         # base turns between -RB_RANGE and +RB_RANGE (rad)
RB_DIRECTION = 1.0     # change to -1.0 if the base turns the wrong way
J2_MIN = -0.6
J2_MAX = 0.6
J1_FIXED = 0.0
J3_FIXED = 0.5

PINCH_CLOSED = 0.04    # pinch number when thumb and index touch
PINCH_OPEN = 0.30      # pinch number when the hand is open
GRIPPER_OPEN = 0.0     # gripper joint value when open
GRIPPER_CLOSED = 0.4  # gripper joint value when closed
# -------------------------------------


class GestureArm(Node):
    def __init__(self):
        super().__init__("gesture_arm")
        self.pub = self.create_publisher(
            JointTrajectory, "/arm_controller/joint_trajectory", 10)
        self.grip_pub = self.create_publisher(
            JointTrajectory, "/gripper_controller/joint_trajectory", 10)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", UDP_PORT))
        self.sock.setblocking(False)
        self.target_rb = 0.0
        self.target_j2 = 0.0
        self.target_g = GRIPPER_OPEN
        self.rb = 0.0
        self.j2 = 0.0
        self.g = GRIPPER_OPEN
        self.got_data = False
        self.create_timer(1.0 / PUBLISH_HZ, self.tick)
        self.get_logger().info(f"Listening on UDP port {UDP_PORT}")

    def read_udp(self):
        while True:
            try:
                data, _ = self.sock.recvfrom(1024)
            except BlockingIOError:
                return
            try:
                values = [float(v) for v in data.decode().split(",")]
            except ValueError:
                continue
            if len(values) < 2:
                continue
            x = min(max(values[0], 0.0), 1.0)
            y = min(max(values[1], 0.0), 1.0)
            self.target_rb = RB_DIRECTION * (x - 0.5) * 2.0 * RB_RANGE
            self.target_j2 = J2_MIN + (1.0 - y) * (J2_MAX - J2_MIN)  # hand up = arm up
            if len(values) >= 3:
                p = (values[2] - PINCH_CLOSED) / (PINCH_OPEN - PINCH_CLOSED)
                p = min(max(p, 0.0), 1.0)
                self.target_g = GRIPPER_CLOSED + p * (GRIPPER_OPEN - GRIPPER_CLOSED)
            if not self.got_data:
                self.rb, self.j2 = self.target_rb, self.target_j2
                self.g = self.target_g
                self.got_data = True

    def tick(self):
        self.read_udp()
        if not self.got_data:
            return
        self.rb += SMOOTHING * (self.target_rb - self.rb)
        self.j2 += SMOOTHING * (self.target_j2 - self.j2)
        self.g += SMOOTHING * (self.target_g - self.g)
        move_time = Duration(sec=0, nanosec=int(MOVE_TIME_S * 1e9))

        msg = JointTrajectory()
        msg.joint_names = ["Joint_RB", "Joint_J1", "Joint_J2", "Joint_J3"]
        point = JointTrajectoryPoint()
        point.positions = [self.rb, J1_FIXED, self.j2, J3_FIXED]
        point.time_from_start = move_time
        msg.points = [point]
        self.pub.publish(msg)

        gmsg = JointTrajectory()
        gmsg.joint_names = ["Joint_GBR", "Joint_GBL", "Joint_GJR", "Joint_GJL"]
        gpoint = JointTrajectoryPoint()
        gpoint.positions = [self.g, -self.g, 0.0, 0.0]
        gpoint.time_from_start = move_time
        gmsg.points = [gpoint]
        self.grip_pub.publish(gmsg)


def main():
    rclpy.init()
    node = GestureArm()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()


if __name__ == "__main__":
    main()
