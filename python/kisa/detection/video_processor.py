# zone_processor.py ── 영상 처리

from detection.detection import YOLODetector
from base_algo.kisa_algo import KISA_ALGO

from shapely.geometry import Polygon
import cv2



class VideoProcessor:
    def __init__(self, device="cuda", alert_cb=None, map_file=None, parent_start_time: float = 0.0):
        self.device = device
        self.detector = YOLODetector(device=self.device)  # YOLODetector 초기화
        self.zone_area = None # areas, area_types 한번에 받아서 kisa_algo에서 처리하게
        self.alert_cb = alert_cb
        self.parent_start_time = parent_start_time
        self.areas = []
        self.area_types = []

    # UI가 ROI를 읽은 뒤 맵 area와 모델 불러오기
    def set_areas_and_model(self, areas, area_types, model_type, alert_cb=None):
        self.areas = areas
        self.area_types = area_types
        # 모델 스위칭
        if model_type:
            self.detector.set_active_model(model_type)
        self.zone_area = KISA_ALGO(alert_cb, areas, area_types, self.parent_start_time)

    # 매 프레임 호출
    def process(self, frame, frame_idx: int, fps: float | None = None , current_time_sec: float | None = None):
        """
        UI가 매 프레임 호출.
          ▸ frame      : BGR ndarray
          ▸ fps(opt.)  : KISA_ALGO 에 전달할 실제 FPS (RTSP 등 가변 옵션)
        """
        # detector의 결과물
        result = self.detector.process_frame(frame)

        # detector의 결과물로 areo_algo(kisa 알고리즘) 돌리기
        if self.zone_area:
            self.zone_area.update(result, frame_idx, current_time=current_time_sec)

        frame_idx += 1

        return result, current_time_sec


    def draw_rois(self, frame):
        for area, area_type in zip(self.areas, self.area_types):
            color = (0, 255, 0) if area_type == "DetectArea" else (0, 0, 255)
            cv2.polylines(frame, [area.astype(int)], isClosed=True, color=color, thickness=2)

            polygon = Polygon(area)
            centroid = polygon.centroid
            mid_x = int(centroid.x)
            mid_y = int(centroid.y)

            top_y = int(min(area[:, 1]))
            bottom_y = int(max(area[:, 1]))

            # 텍스트 중앙에 배치
            text = f"{area_type}"
            text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)[0]

            cv2.putText(frame, text, (mid_x, mid_y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2, cv2.LINE_AA)

        return frame

