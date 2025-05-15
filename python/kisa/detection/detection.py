# detection.py ── Ultralytics YOLO v8 검출 · 추적 래퍼
from ultralytics import YOLO
from pathlib import Path
import sys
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
MODEL_PATH = (BASE_DIR / "weights" / "last.pt").as_posix()

# MODEL_PATH = (BASE_DIR / "weights" / "yolov11_all_data_without_aug_150_epochs.pt").as_posix()


class YOLODetector:
    def __init__(self, src:str, device:str="cuda"):
        self.stream = YOLO(MODEL_PATH).track(
            source=src, classes=[0,1], imgsz=640,
            conf=0.25, device=device, persist=True, stream=True,
            verbose=False, tracker="botsort.yaml" 
        )
        self.iterator = iter(self.stream)

    def __iter__(self):
        return self

    def __next__(self):
        return next(self.iterator)          # ultralytics.engine.results.Results