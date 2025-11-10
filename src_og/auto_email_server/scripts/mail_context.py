import json
import sys
from pathlib import Path

import requests
import cv2  # 如果沒有安裝就先: pip install opencv-python

# ====== 這裡改成你「筆電」的 IP ======
OLLAMA_URL = "http://192.168.50.120:11434/api/generate"
MODEL_NAME = "llama3.2:3b"
# ==================================


EMAIL_PROMPT_TEMPLATE = """
你是一個災害監控機器人的值班人員助手，請幫我寫一封寄給值班人員的 Email。

請根據以下「偵測結果 JSON」，用正式且簡潔的繁體中文產生：

- 負責處理此事件的建築維運管理部門 (department)
- 主旨（subject）
- 內文（body）：建議包含：
  - 發生什麼事件（依據 label 說人話）
  - 事件信心度（confidence）
  - 事件時間（time）
  - 機器人目前座標（pose.x, pose.y, pose.z）
  - 影像檔路徑（image_path，可提供參考）
  - 建議的下一步處置（例如：請值班人員確認現場、安全檢查等）

偵測結果 JSON 如下：
{event_json}

請嚴格輸出以下 JSON 格式（不要加註解，不要多餘文字）：

{{
  "department": "這裡填入 Email 收件部門",
  "subject": "這裡填入 Email 主旨",
  "body": "這裡填入 Email 內文，可以多行"
}}
"""


def generate_email_for_detection(detection: dict) -> dict:
    """把偵測結果丟給 Ollama，回傳 department / subject / body"""
    event_json = json.dumps(detection, ensure_ascii=False, indent=2)
    prompt = EMAIL_PROMPT_TEMPLATE.format(event_json=event_json)

    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.3,
        },
    }

    # 1) 先確保就算 Ollama 掛掉也不會讓程式整個炸掉
    try:
        resp = requests.post(OLLAMA_URL, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        raw_text = data.get("response", "").strip()
    except Exception as e:
        print(f"⚠️ 無法連線到 Ollama 或回傳錯誤：{e}")
        # fallback：至少組一封基本通知信
        fallback_body = json.dumps(detection, ensure_ascii=False, indent=2)
        return {
            "department": "",
            "subject": f"[{detection.get('label', '事件')}] 自動警示通知",
            "body": f"偵測到事件，語言模型未能回應，請人工參考以下偵測結果：\n{fallback_body}",
        }

    # 2) 嘗試把 LLM 回傳的文字 parse 成 JSON
    try:
        email = json.loads(raw_text)
        department = email.get("department", "").strip()
        subject = email.get("subject", "").strip()
        body = email.get("body", "").strip()
        if not subject or not body:
            raise ValueError("subject/body 為空")
    except Exception as e:
        print(f"⚠️ LLM 回傳內容無法解析成預期 JSON：{e}")
        # 如果不是乾淨的 JSON，就直接把原文字當成 body
        fallback_body = raw_text or json.dumps(detection, ensure_ascii=False, indent=2)
        return {
            "department": "",
            "subject": f"[{detection.get('label', '事件')}] 自動警示通知",
            "body": f"語言模型回傳格式異常，原始回應如下：\n{fallback_body}",
        }

    return {
        "department": department,
        "subject": subject,
        "body": body,
    }


def load_detection_and_image(stem: str):
    """
    stem: 不含副檔名的檔名，例如 "202511050258"
    會去讀:
      ../yolo_detect_return/202511050258.json
      ../yolo_detect_return/202511050258.png 或 .jpg
    """
    # 目前這個 .py 檔所在的位置
    here = Path(__file__).resolve().parent

    # ../yolo_detect_return
    data_dir = (here / "../yolo_detect_return").resolve()

    json_path = data_dir / f"{stem}.json"

    if not json_path.exists():
        raise FileNotFoundError(f"找不到偵測 JSON 檔案：{json_path}")

    # 讀 JSON
    with json_path.open("r", encoding="utf-8") as f:
        detection = json.load(f)

    # 圖片副檔名：先試 .png，再試 .jpg
    img_path_candidates = [
        data_dir / f"{stem}.png",
        data_dir / f"{stem}.jpg",
    ]

    img_path = None
    image = None
    for p in img_path_candidates:
        if p.exists():
            img_path = p
            image = cv2.imread(str(p))
            break

    if image is None:
        print(f"⚠️ 無法讀取圖片，或圖片不存在：{img_path_candidates[0]} / {img_path_candidates[1]}")
        img_path_str = str(img_path_candidates[0])  # 至少回傳一個預期路徑字串
    else:
        img_path_str = str(img_path)

    return detection, image, img_path_str


if __name__ == "__main__":
    # 可以從命令列指定 stem，沒給就用預設
    # 用法例如：python mail_context.py 202511051500
    if len(sys.argv) >= 2:
        stem = sys.argv[1]
    else:
        stem = "202511051500"

    detection, image, img_path = load_detection_and_image(stem)

    # 如果 detection 裡沒有 image_path，也可以補上
    detection.setdefault("image_path", img_path)

    email = generate_email_for_detection(detection)

    print("=== 自動產生的 Email ===")
    print("Department:", email.get("department", ""))
    print("Subject:", email["subject"])
    print("Body:\n", email["body"])
