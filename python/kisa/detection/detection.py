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
            # MODEL_NAME = "250619_yolov11l_without_coco_album_finetuned_epo_20.pt"
            # MODEL_NAME = "250714_khd_best.pt"
            MODEL_NAME = "250715_khd_best_v2.pt"
            # MODEL_NAME = "250510_last.pt" ##yolov11 medium

            model_path = (BASE_DIR / "weights" / MODEL_NAME).as_posix()
        self.device = device
        self.model_path = model_path
        self.model = YOLO(model_path)
        print("yolo start")
        self.tracker = OCSORTTracker()

        print(f"[YOLODetector] 현재 로드된 모델: {self.model_path}")
        # self._warmup_model()

    def _warmup_model(self):
        """모델과 GPU 메모리 워밍업"""
        dummy_frame = np.zeros((640, 640, 3), dtype=np.uint8)
        dummy_dets = np.array([[100, 100, 200, 200, 0.9]])

        # 임베딩 모델 워밍업
        if hasattr(self.tracker.tracker, 'embedder'):
            self.tracker.tracker.embedder.compute_embedding(
                dummy_frame, dummy_dets[:, :4], "warmup:0"
            )

    def load_model(self, model_path):
        self.model_path = model_path
        self.model = YOLO(model_path)
        print(f"[YOLODetector] 모델이 변경됨 → {self.model_path}")

    def process_frame(self, frame):

        pre_frame = preprocess_frame(frame)


        results = self.model.predict(
            source=pre_frame, classes=0, imgsz=640,
            conf=0.3, device=self.device, stream=False, verbose=False
        )

        result = next(iter(results))

        bboxes = result.boxes.xyxy.cpu().numpy()  # (N, 4)
        scores = result.boxes.conf.cpu().numpy()  # (N,)
        classes = result.boxes.cls.cpu().numpy()  # (N,)

        ### === 박스 또는 프레임 대비 비율 필터링 ===
        filtered = []
        for i, bbox in enumerate(bboxes):
            x1, y1, x2, y2 = bbox
            bw = x2 - x1
            bh = y2 - y1
            ratio = bh / (bw + 1e-5) #bbox ratio
            frame_area = frame.shape[1] * frame.shape[0]
            bbox_area = bw * bh
            area = bbox_area / frame_area #프레임 대비 bbox 영역
            if 0.45 < ratio < 4.5 and area < 0.2:
                filtered.append((bbox, scores[i], classes[i]))
            else:
                print(f"@@@ Filtered out bbox {i}: ratio={ratio:.2f}, area={area:.2f}")
                pass

        if filtered:
            bboxes, scores, classes = zip(*filtered)
            bboxes = np.array(bboxes)
            scores = np.array(scores)
            classes = np.array(classes)
        else:
            bboxes = np.empty((0,4))
            scores = np.array([])
            classes = np.array([])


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
