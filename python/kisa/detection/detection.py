# detection.py ── Ultralytics YOLO v8 검출 · 추적 래퍼
from ultralytics import YOLO
from pathlib import Path
import sys
from opencv.process_frame import preprocess_frame
# MODEL_PATH = "./weights/person_face_yolo11m.pt"
# MODEL_PATH = (Path(__file__).resolve().parent / "weights" / "person_face_yolo11m.pt").as_posix()
# MODEL_PATH = (MAIN_DIR / "weights" / "kisa_person_coco_bdd_llv_robo_full_yolov11m_epoch82.pt").as_posix()

# MAIN_DIR = Path(__file__).resolve().parent.parent  # ../ (kisa/)
# MODEL_PATH = (MAIN_DIR / "weights" / "yolov11_all_data_without_aug_150_epochs.pt").as_posix()
# frozen 체크
if getattr(sys, 'frozen', False):
    # onefile 모드로 묶였을 때 압축 해제된 경로
    BASE_DIR = Path(sys._MEIPASS)
else:
    # 평상시 스크립트 위치 기준
    BASE_DIR = Path(__file__).resolve().parent.parent

# khd
MODEL_PATH = (BASE_DIR / "weights" / "250526_last.pt").as_posix()

# MODEL_PATH = (BASE_DIR / "weights" / "yolov11_all_data_without_aug_150_epochs.pt").as_posix()
from detection.OC_SORT_tracker import OCSORTTracker
import numpy as np

class YOLODetector:
    def __init__(self, device:str="cuda"):
        self.model = YOLO(MODEL_PATH)
        self.device = device
        self.tracker = OCSORTTracker()
        # self.tracker = DEEPSORTTracker()

    def process_frame(self, frame):

        results = self.model.predict(
            source=preprocess_frame(frame), classes=[0], imgsz=640,
            conf=0.25, device=self.device, stream=False, verbose=False
        )

        result = next(iter(results))
        if len(result.boxes) == 0:
            return []
        
        bboxes = result.boxes.xyxy.cpu().numpy()  # (N, 4)
        scores = result.boxes.conf.cpu().numpy()  # (N,)
        classes = result.boxes.cls.cpu().numpy()  # (N,)

        dets = np.concatenate([bboxes, scores[:, None]], axis=1)  # (N, 5)
        img_info = frame.shape[:2]  # (height, width)
        img_size = frame.shape[:2]  # (height, width)
        
        # OC_SORT
        tracks = self.tracker.update(dets, img_info, img_size)

        return tracks  # [{bbox, track_id, score, class}, ...]
