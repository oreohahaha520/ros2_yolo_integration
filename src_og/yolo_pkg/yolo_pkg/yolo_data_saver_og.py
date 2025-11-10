import os
import cv2
import json
import time
from datetime import datetime
# 'pose' 變數實際上是來自 AMCL 的 position (geometry_msgs/Point)


class yolo_data_saver:
    """
    功能：
        負責儲存 YOLO 偵測到的圖片與相關資料（如標籤、信心度、位姿）到指定目錄。
        可設定儲存間隔時間，避免過於頻繁地寫檔。
    """

    def __init__(self, save_dir=None, save_interval=10.0):
        """
        參數:
            save_dir (str): 儲存圖片與 JSON 的資料夾
            save_interval (float): 兩次儲存的最小時間間隔（秒）
        """
        # ✅ 如果外面沒指定，就用容器內的掛載路徑
        #  對應 docker run: -v "$(pwd)/yolo_detect_return:/workspaces/yolo_detect_return"
        if save_dir is None:
            save_dir = "/workspaces/yolo_detect_return"

        self.save_dir = save_dir
        self.save_interval = save_interval
        self.last_save_time = 0.0 # 上次儲存時間戳記

        # 建立儲存資料夾（如果不存在）
        os.makedirs(self.save_dir, exist_ok=True)
        print(f"✅ Detection results will be saved to: {self.save_dir}")

    def save_detection(self, image, label=None, confidence=None, pose=None, detections=None, draw_info_on_image=None):
        """
        可接受單一物件(label/confidence) 或多筆 detections list。
        """
        current_time = time.time()
        if current_time - getattr(self, "last_save_time", 0) < getattr(self, "save_interval", 3):
            return False
        
        self.last_save_time = current_time
        os.makedirs(self.save_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]

        # 如果 detections 有值，表示多物件
        if detections:
            targets = detections
        else:
            targets = [{"label": label, "confidence": confidence}]

        for det in targets:
            label = det["label"]
            conf = float(det.get("confidence", 0))
            filename = f"{label}_{timestamp}"
            img_path = os.path.join(self.save_dir, f"{filename}.jpg")
            json_path = os.path.join(self.save_dir, f"{filename}.json")

            # 儲存圖片
            cv2.imwrite(img_path, image)

            # 寫入 JSON
            record = {
                "time": timestamp,
                "label": label,
                "confidence": conf,
                "pose": {
                    "x": getattr(pose, "x", None) if pose else None,
                    "y": getattr(pose, "y", None) if pose else None,
                    "z": getattr(pose, "z", None) if pose else None,
                },
                "image_path": img_path
            }
            with open(json_path, "w") as f:
                json.dump(record, f, indent=4)

            print(f"💾 Saved detection: {label} ({conf:.2f}) → {img_path}")
