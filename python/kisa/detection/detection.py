# detection.py ── Ultralytics YOLO v8 검출 · 추적 래퍼
from ultralytics import YOLO
from pathlib import Path
import sys
import cv2
import numpy as np
from opencv.process_frame import preprocess_frame
from PySide6.QtWidgets import QApplication
from detection.OC_SORT_tracker import OCSORTTracker
# from detection.DEEP_OC_SORT_tracker import OCSORTTracker
import pprint


# frozen 체크
if getattr(sys, 'frozen', False):
    # onefile 모드로 묶였을 때 압축 해제된 경로
    BASE_DIR = Path(sys._MEIPASS)
else:
    # 평상시 스크립트 위치 기준
    BASE_DIR = Path(__file__).resolve().parent.parent


class YOLODetector:
    def __init__(self, device:str="cuda", model_path: str = None):
        if model_path is None:
            BASE_DIR = Path(__file__).resolve().parent.parent
            NORMAL_MODEL_NAME = "250722_large_kisa.pt"
            COUNT_MODEL_NAME = "yolo11l.pt"
            normal_model_path = (BASE_DIR / "weights" / NORMAL_MODEL_NAME).as_posix()
            count_model_path = (BASE_DIR / "weights" / COUNT_MODEL_NAME).as_posix()
        self.device = device
        self.models = {
            'NORMAL' : YOLO(normal_model_path),
            'COUNT' : YOLO(count_model_path)
        }

        self.active_model = self.models["NORMAL"]
        self.active_model_type = 'NORMAL'

        self.tracker = OCSORTTracker()

        print(f"[YOLODetector] 모델 NORMAL 로드 완료: {normal_model_path}")
        print(f"[YOLODetector] 모델 COUNT 로드 완료: {count_model_path}")
        print(f"[YOLODETECTOR] 현재 활성 모델: {self.active_model_type}")

    def set_active_model(self, model_type: str):
        if model_type in self.models:
            if self.active_model_type != model_type:
                self.active_model = self.models[model_type]
                self.active_model_type = model_type
                print(f"[YOLODetector] 활성 모델이 '{model_type}'으로 변경되었습니다.")
        else:
            print(f"[WARNING] 존재하지 않는 모델 타입입니다: {model_type}")
    
    # 프로그램 내에서 모델 선택하는거 있었을때 있던 함수라 없애지 않고 주석처리만.
    # def load_model(self, model_path):
    #     self.model_path = model_path
    #     self.model = YOLO(model_path)
    #     print(f"[YOLODetector] 모델이 변경됨 → {self.model_path}")

    def process_frame(self, frame):

        # pre_frame = preprocess_frame(frame)

        results = self.active_model.predict(
            source=frame, classes=0, imgsz=640,
            device=self.device, stream=False, verbose=False, iou=0.45,
            conf=0.3,
        )

        result = next(iter(results))

        bboxes = result.boxes.xyxy.cpu().numpy()  # (N, 4)
        scores = result.boxes.conf.cpu().numpy()  # (N,)
        classes = result.boxes.cls.cpu().numpy()  # (N,)

        ### === 박스 또는 프레임 대비 비율 필터링 ===
        # bboxes, scores, classes = self.filter_bboxes(bboxes, scores, classes, frame.shape,
        #     min_ratio=0.45, max_ratio=5.0, max_area=0.2
        # )

        # self.display_yolo_results(frame, bboxes, scores, classes)

        dets = np.concatenate([bboxes, scores[:, None]], axis=1)
        img_info = frame.shape[:2]
        img_size = frame.shape[:2]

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
        display_image = frame.copy()


        if len(bboxes) > 0:
            for (x1, y1, x2, y2), score, cls in zip(bboxes, scores, classes):

                cv2.rectangle(display_image, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)  # 초록색 사각형

                label = f"Conf: {score:.2f}"
                cv2.putText(display_image, label, (int(x1), int(y1)-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)


        cv2.imshow("YOLO Detection Results", display_image)
        cv2.waitKey(1)

    def filter_bboxes(self, bboxes, scores, classes, frame_shape, min_ratio=None, max_ratio=None, max_area=None):
        """
        박스 비율, 프레임 대비 크기 기반 필터링 함수

        Parameters:
            bboxes: (N, 4) np.array
            scores: (N,) np.array
            classes: (N,) np.array
            frame_shape: (height, width, ...)
            min_ratio: 최소 세로/가로 비율
            max_ratio: 최대 세로/가로 비율
            max_area: 최대 프레임 대비 bbox 영역 비율

        Returns:
            (bboxes_filtered, scores_filtered, classes_filtered)
        """
        filtered = []
        frame_area = frame_shape[1] * frame_shape[0]
        for i, bbox in enumerate(bboxes):
            x1, y1, x2, y2 = bbox
            bw = x2 - x1
            bh = y2 - y1
            ratio = bh / (bw + 1e-5)
            bbox_area = bw * bh
            area = bbox_area / frame_area
            if min_ratio < ratio < max_ratio and area < max_area:
                filtered.append((bbox, scores[i], classes[i]))
            else:
                pass
        if filtered:
            bboxes_f, scores_f, classes_f = zip(*filtered)
            return np.array(bboxes_f), np.array(scores_f), np.array(classes_f)
        else:
            # 모두 걸러질 경우 빈 배열 반환
            return np.empty((0, 4)), np.array([]), np.array([])