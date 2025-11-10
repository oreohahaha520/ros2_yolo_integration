import os
import cv2
import json
import time
from datetime import datetime


class yolo_data_saver:
    """
    功能：
        只負責「定期」把當下的 YOLO 偵測結果存成：
        - 一張影像（已經在外面畫好 bbox）
        - 一個 JSON（label, confidence, pose, image_path, bbox）
    """

    def __init__(self, save_dir=None, save_interval=10.0):
        """
        參數:
            save_dir (str): 儲存圖片與 JSON 的資料夾
            save_interval (float): 兩次儲存的最小時間間隔（秒）
        """
        if save_dir is None:
            save_dir = "/workspaces/yolo_detect_return"

        self.save_dir = save_dir
        self.save_interval = save_interval
        self.last_save_time = 0.0  # 上次儲存時間戳記

        os.makedirs(self.save_dir, exist_ok=True)
        print(f"✅ Detection results will be saved to: {self.save_dir}")

    def save_detection(self, image, detections, pose=None):
        """
        參數：
            image (np.ndarray):
                已經畫好 bbox / label 的完整畫面（由 BoundingBoxVisualizer 負責畫）
            detections (list[dict]):
                get_tags_and_boxes() 回傳的格式
            pose:
                - None
                - 或 (x, y, z) 的 tuple / list

        回傳：
            list[dict] 或 None
        """

        # 1) 時間間隔判斷（節流）
        current_time = time.time()
        dt = current_time - self.last_save_time
        if dt < self.save_interval:
            # 間隔不到，不存
            return None

        self.last_save_time = current_time
        os.makedirs(self.save_dir, exist_ok=True)

        # 2) 解析 pose (期待是一個 (x, y, z) tuple/list)
        px = py = pz = None
        if pose is not None:
            try:
                # 支援 list / tuple
                if isinstance(pose, (list, tuple)) and len(pose) >= 3:
                    px, py, pz = float(pose[0]), float(pose[1]), float(pose[2])
                else:
                    # 預防你不小心又丟 Point 進來
                    px = getattr(pose, "x", None)
                    py = getattr(pose, "y", None)
                    pz = getattr(pose, "z", None)
            except Exception as e:
                print(f"⚠️ save_detection: error parsing pose => {e}")
                px = py = pz = None

        # debug 看一下目前 pose
        print(f"🌍 yolo_data_saver pose = x:{px}, y:{py}, z:{pz}")

        # 3) 統一時間戳記
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]

        saved_records = []

        for det in detections:
            label = det.get("label", "unknown")
            conf = float(det.get("confidence", 0.0))
            box = det.get("box", None)  # (x1, y1, x2, y2) 或 None

            # 檔名：label_時間戳
            filename = f"{label}_{timestamp}"
            img_path = os.path.join(self.save_dir, f"{filename}.jpg")
            json_path = os.path.join(self.save_dir, f"{filename}.json")

            # 4) 儲存圖片（用目前完整畫面）
            cv2.imwrite(img_path, image)

            # 5) 準備 JSON record
            record = {
                "time": timestamp,
                "label": label,
                "confidence": conf,
                "pose": {
                    "x": px,
                    "y": py,
                    "z": pz,
                },
                "image_path": img_path,
            }

            # 如果有 bbox，就寫進 JSON
            if box is not None:
                x1, y1, x2, y2 = box
                record["bbox"] = {
                    "x1": int(x1),
                    "y1": int(y1),
                    "x2": int(x2),
                    "y2": int(y2),
                }

            # 6) 寫入 JSON 檔
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(record, f, indent=4, ensure_ascii=False)

            saved_records.append(record)
            print(f"💾 Saved detection: {label} ({conf:.2f}) → {img_path}")

        return saved_records
