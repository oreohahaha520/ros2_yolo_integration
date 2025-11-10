from rclpy.node import Node
from sensor_msgs.msg import CompressedImage, Imu, Image
from std_msgs.msg import String, Bool
from geometry_msgs.msg import PointStamped
from geometry_msgs.msg import PoseWithCovarianceStamped


class RosCommunicator(Node):
    def __init__(self):
        super().__init__("RosCommunicator")

        # --- Subscriber and Publisher Initialization ---
        self.subscriber_dict = {
            "rgb_compress": {
                "topic": "/out/compressed",
                "msg_type": CompressedImage,
                "callback": self._image_sub_callback,
            },
            "imu": {
                "topic": "/imu/data",
                "msg_type": Imu,
                "callback": self._imu_sub_callback,
            },
            "depth_image_compress": {
                "topic": "/camera/depth/compressed",
                "msg_type": CompressedImage,
                "callback": self._depth_image_compress_sub_callback,
            },
            "depth_image": {
                "topic": "/camera/depth/image_raw",
                "msg_type": Image,
                "callback": self._depth_image_sub_callback,
            },
            "target_label": {
                "topic": "/target_label",
                "msg_type": String,
                "callback": self._target_label_sub_callback,
            },
        }

        self.publisher_dict = {
            "yolo_image": {
                "topic": "/yolo/detection/compressed",
                "msg_type": CompressedImage,
            },
            "point": {
                "topic": "/yolo/detection/position",
                "msg_type": PointStamped,
            },
            "object_offset": {
                "topic": "/yolo/object/offset",
                "msg_type": String,
            },
            "detection_status": {
                "topic": "/yolo/detection/status",
                "msg_type": Bool,
            },
        }

        # --- 新增 SLAM pose (/pose) Subscriber ---
        # 這裡沿用 latest_amcl_pose 這個變數名，外面呼叫 get_latest_amcl_pose() 就不用改
        self.latest_amcl_pose = None
        self.create_subscription(
            PoseWithCovarianceStamped,   # slam_toolbox 的 /pose 型別
            "/pose",                     # ✅ 改成訂 /pose，不再是 /amcl_pose
            self._amcl_pose_callback,
            10,
        )
        self.get_logger().info("✅ /pose (PoseWithCovarianceStamped) subscriber initialized.")

        # Initialize Subscribers
        self.latest_data = {}
        for key, sub in self.subscriber_dict.items():
            self.latest_data[key] = None
            msg_type = sub["msg_type"]
            topic = sub["topic"]
            callback = sub["callback"]
            self.create_subscription(msg_type, topic, callback, 10)

        # Initialize Publishers
        self.publisher_instances = {}
        for key, pub in self.publisher_dict.items():
            self.publisher_instances[key] = self.create_publisher(
                pub["msg_type"], pub["topic"], 10
            )

    # --- Callback Functions ---
    def _image_sub_callback(self, msg):
        self.latest_data["rgb_compress"] = msg

    def _imu_sub_callback(self, msg):
        self.latest_data["imu"] = msg

    def _depth_image_sub_callback(self, msg):
        self.latest_data["depth_image"] = msg

    def _depth_image_compress_sub_callback(self, msg):
        self.latest_data["depth_image_compress"] = msg

    def _target_label_sub_callback(self, msg):
        self.latest_data["target_label"] = msg

    # --- Getter Functions ---
    def get_latest_data(self, key):
        return self.latest_data.get(key)

    # --- Publisher Functions ---
    def publish_data(self, key, data):
        try:
            publisher = self.publisher_instances.get(key)
            if publisher:
                publisher.publish(data)
            else:
                self.get_logger().error(f"No publisher found for key: {key}")
        except Exception as e:
            self.get_logger().error(f"Could not publish data for {key}: {e}")

    # --- SLAM Pose (/pose) Callbacks & Getter ---
    def _amcl_pose_callback(self, msg: PoseWithCovarianceStamped):
        """接收 SLAM 的 /pose（PoseWithCovarianceStamped）"""
        self.latest_amcl_pose = msg

        # 小小 debug：看到目前 pose
        p = msg.pose.pose.position
        self.get_logger().info(
            f"[RosCommunicator] /pose updated: x={p.x:.2f}, y={p.y:.2f}, z={p.z:.2f}"
        )

    def get_latest_amcl_pose(self):
        """
        給 YOLO / BoundingBoxVisualizer 用的 getter：
        回傳最新的 SLAM pose（/pose）
        """
        if self.latest_amcl_pose is None:
            self.get_logger().warn("⚠️ get_latest_amcl_pose: no /pose data yet")
        return self.latest_amcl_pose
