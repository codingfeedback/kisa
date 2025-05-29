# detection.py ── Ultralytics YOLO v8 검출 · 추적 래퍼
from ultralytics import YOLO
from pathlib import Path
import sys
import cv2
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

        pre_frame = preprocess_frame(frame)

        results = self.model.predict(
            source=preprocess_frame(frame), classes=0, imgsz=640,
            conf=0.15, device=self.device, stream=False, verbose=False
        )

        result = next(iter(results))
        if len(result.boxes) == 0:
            self.display_yolo_results(pre_frame, [], [], [])
            return []
        
        bboxes = result.boxes.xyxy.cpu().numpy()  # (N, 4)
        scores = result.boxes.conf.cpu().numpy()  # (N,)
        classes = result.boxes.cls.cpu().numpy()  # (N,)

        # YOLO 검출 결과를 원본 이미지에 표시
        self.display_yolo_results(pre_frame, bboxes, scores, classes)

        dets = np.concatenate([bboxes, scores[:, None]], axis=1)  # (N, 5)
        img_info = frame.shape[:2]  # (height, width)
        img_size = frame.shape[:2]  # (height, width)

        # OC_SORT
        tracks = self.tracker.update(dets, img_info, img_size)

        return tracks  # [{bbox, track_id, score, class}, ...]
    
    def display_yolo_results(self, frame, bboxes, scores, classes):
        """
        YOLO로 검출된 결과를 원본 이미지에 표시
        
        Parameters:
        - frame: 원본 이미지
        - bboxes: YOLO로 검출된 바운딩 박스들 (N, 4) [x1, y1, x2, y2]
        - scores: 각 바운딩 박스의 confidence 값 (N,)
        - classes: 각 바운딩 박스의 클래스 ID (N,)
        """
        display_image = frame.copy()  # 원본 이미지 복사

        # 검출된 바운딩 박스가 있는 경우에만 그리기
        if len(bboxes) > 0:
            for (x1, y1, x2, y2), score, cls in zip(bboxes, scores, classes):
                # 바운딩 박스 그리기
                cv2.rectangle(display_image, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)  # 초록색 사각형
                # 클래스와 confidence 값 표시
                label = f"Class: {int(cls)}, Conf: {score:.2f}"
                cv2.putText(display_image, label, (int(x1), int(y1)-10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
        
        # 결과 표시 (검출 여부와 상관없이 항상 원본 프레임 띄우기)
        cv2.imshow("YOLO Detection Results", display_image)
        cv2.waitKey(1)  # 1ms 대기 (다음 프레임으로 넘어가기 위해)
