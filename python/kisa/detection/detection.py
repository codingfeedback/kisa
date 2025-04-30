# detection.py ── Ultralytics YOLO v8 검출 · 추적 래퍼
from ultralytics import YOLO
from pathlib import Path
# MODEL_PATH = "./weights/person_face_yolo11m.pt"
# MODEL_PATH = (Path(__file__).resolve().parent / "weights" / "person_face_yolo11m.pt").as_posix()
MAIN_DIR = Path(__file__).resolve().parent.parent  # ../ (kisa/)
MODEL_PATH = (MAIN_DIR / "weights" / "kisa_person_coco_bdd_llv_robo_full_yolov11m_epoch82.pt").as_posix()


class YOLODetector:
    def __init__(self, src:str, device:str="cuda"):
        self.stream = YOLO(MODEL_PATH).track(
            source=src, classes=[0,1], imgsz=640,
            conf=0.5, device=device, persist=True, stream=True,
            verbose=False, tracker="botsort.yaml" 
        )
        self.iterator = iter(self.stream)

    def __iter__(self):
        return self

    def __next__(self):
        return next(self.iterator)          # ultralytics.engine.results.Results