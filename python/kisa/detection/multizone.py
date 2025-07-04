from detection.detection import YOLODetector
# from detection.kisa_algo_LOI_INT import KISA_ALGO
from base_algo.kisa_algo import KISA_ALGO
from utils.utils import parse_map_file
from shapely.geometry import Polygon
import os
import cv2

class MultiZoneManager:
    def __init__(self, src, device="cuda", alert_cb=None, parent_start_time=None, map_file=None):
        self.device = device
        self.src = src
        self.alert_cb = alert_cb
        self.frame_idx = 0
        self.zone_area = None # areas, area_types 한번에 받아서 kisa_algo에서 처리하게 
        # self.tracks = []  # 여러 ZoneTracker 저장
        self.areas = []
        self.area_types = []
        self.fps = 25  # 기본 FPS
        self.cap = None
        self.frame_width = None
        self.frame_height = None
        self.parent_start_time = parent_start_time or 0
        self.map_file = map_file
        self.detector = YOLODetector(device=self.device)  # YOLODetector 초기화

        self.is_rtsp = src.startswith("rtsp://")

        self._load()

    def _load(self):
        print(f"Mulktizon Manager Loading video source: {self.src}")
        try :
            if self.is_rtsp:
                self.cap = cv2.VideoCapture(self.src)
                self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                self.cap.set(cv2.CAP_PROP_FPS, 30)
            else:
                self.cap = cv2.VideoCapture(self.src)
            
            self.fps = self.cap.get(cv2.CAP_PROP_FPS)  
            self.frame_width = self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)
            self.frame_height = self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        except Exception as e:
            print(f"[ERROR] Failed to open video source: {self.src}")
            print(e)
            return

        # 동영상과 같은 경로에서 .map 또는 .xml 파일 찾기
        base_path = os.path.splitext(self.src)[0]
        map_path = base_path + ".map"
        xml_path = base_path + ".xml"
        
                # .map → .xml 순으로 시도
        if os.path.exists(map_path):
            self.areas, self.area_types = parse_map_file(map_path)
            print(f"✅ ROI loaded from .map: {map_path}")
        elif os.path.exists(xml_path):
            self.areas, self.area_types = parse_map_file(xml_path)
            print(f"✅ ROI loaded from .xml: {xml_path}")
        else:
            print(f"[ERROR] ROI file not found: {map_path} or {xml_path}")
            # return
        
        if not self.areas or not self.area_types:
            print("[ERROR] No ROI loaded.")
            if self.map_file is not None:
                print(f"Loading ROI from specified map file: {self.map_file}")
                self.areas, self.area_types = parse_map_file(self.map_file)
                if not self.areas or not self.area_types:
                    print(f"[ERROR] No ROI loaded from {self.map_file}")
            # return
        print(f"####Loaded {self.areas} areas with types: {self.area_types}")

        self.zone_area = KISA_ALGO(self.alert_cb, self.areas, self.area_types, self.parent_start_time)
        # for area, area_type in zip(self.areas, self.area_types):
        #     self.tracks.append(KISA_ALGO(self.alert_cb, area, area_type, self.parent_start_time))

    def update(self):
        if not hasattr(self, "detector"):
            return None, True  
        
        if self.cap is None or not self.cap.isOpened():
            print("[WARNING] cap is already released or not opened")
            return None, True
        
        ret, frame = self.cap.read()
        if not ret:
            print(f"[Frame {self.frame_idx}] No more frames to process.")
            return None, True
        
        result = self.detector.process_frame(frame)
        
        if self.zone_area:
            self.zone_area.update(result, frame_idx=self.frame_idx, fps=self.fps)
        # for trk in self.tracks:
        #     trk.update(result, frame_idx=self.frame_idx, fps=self.fps)
        # cv2.imshow("frame", result.orig_img)
        # cv2.waitKey(1)
        self.frame_idx += 1
        return frame, False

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
            # text_x = int((area[0][0] + area[2][0] - text_size[0]) / 2)
            # text_y = int((area[0][1] + area[2][1] + text_size[1]) / 2)
            cv2.putText(frame, text, (mid_x, mid_y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2, cv2.LINE_AA)

            # DetectArea가 아닐 때만 세로선 그리기
            if area_type != "DetectArea":
                cv2.line(frame, (mid_x, top_y), (mid_x, bottom_y), color, 2)
                
        return frame
    
        
    def set_areas(self, areas, area_types, alert_cb):
        self.areas = areas
        self.area_types = area_types
        self.zone_area = KISA_ALGO(alert_cb, areas, area_types, self.parent_start_time)
        # self.tracks = [
        #     KISA_ALGO(alert_cb, area, typ, self.parent_start_time)
        #     for area, typ in zip(areas, area_types)
        # ]

        
    def release(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None
