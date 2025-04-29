from ultralytics import YOLO

# 모델 초기화 (사람 탐지용)
model = YOLO("yolo11m_coco_bdd_llv_robo_epoch24.pt")  # 필요시 경로 수정

def detect_persons(frame):
    """
    frame: BGR 이미지 (OpenCV frame)
    return: list of (id, bbox) → bbox = [x1, y1, x2, y2]
    """
    results = model.predict(
        frame,
        conf=0.4,
        iou=0.5,
        classes=[0],
        verbose=False,
        device="cuda"
    )
    detections = []

    if results and len(results[0].boxes) > 0:
        for i, box in enumerate(results[0].boxes.xyxy.cpu().numpy()):
            x1, y1, x2, y2 = map(int, box)
            detections.append((i, [x1, y1, x2, y2]))  # i는 ID, bbox는 [x1, y1, x2, y2]

    return detections
