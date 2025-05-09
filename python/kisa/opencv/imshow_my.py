import cv2
from detection.detection import YOLODetector
from detection.tracker import ZoneTracker
from utils.utils import parse_map_file
import numpy as np
import os
import time
from shapely.geometry import Polygon

def imshow_with_detection(src, device="cuda"):
    events = []  # 이벤트 저장 리스트

    # 동영상 캡처 객체로 FPS 얻기
    cap = cv2.VideoCapture(src)
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    def alert_cb(event, pid, current_time):
        nonlocal events
        events.append({
            "event_type": event,
            "pid": pid,
            "time": current_time
        })
        print(f"{event} detected for ID: {pid} at {current_time:.2f}s")



    map_file_dir = "map_files"
    map_file_name = "_".join(os.path.basename(src).split("_")[:2]) + ".map"
    map_file = map_file_dir + "/" + map_file_name
    areas, area_types = parse_map_file(map_file)

    if areas is None or area_types is None:
        return
    
    # Detector 및 Tracker 초기화
    detector = YOLODetector(src, device)

    # Intrusion과 Loitering 영역 분리
    intrusion_area = None
    loitering_area = None
    
    for area, area_type in zip(areas, area_types):
        if area_type == "Intrusion":
            intrusion_area = area
            tracker = ZoneTracker(alert_cb, intrusion_area, area_type)
        elif area_type == "Loitering":
            loitering_area = area
            tracker = ZoneTracker(alert_cb, loitering_area, area_type)

    frame_idx = 0
    
    # 영상 처리 루프
    for result in detector:
        frame = result.plot()  # YOLO 결과를 프레임에 그림
        
        # Tracker 업데이트
        tracker.update(result, frame_idx, fps)
        
         # map 파일에서 읽은 영역 그리기 및 텍스트 추가
        for i, (area, area_type) in enumerate(zip(areas, area_types)):
            # polygon = Polygon(area)
            # centroid = polygon.centroid
            
            
            color = (0, 255, 0) if area_type == "DetectArea" else (0, 0, 255)  # DetectArea는 초록색, Loitering은 빨간색
            cv2.polylines(frame, [area], isClosed=True, color=color, thickness=2)
            
            text = f"{area_type}"
            text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)[0]
            text_x = int((area[0][0] + area[2][0] - text_size[0]) / 2)  # 영역의 중앙에 텍스트 배치
            text_y = int((area[0][1] + area[2][1] + text_size[1]) / 2)
            
            # cv2.putText(frame, text, (text_x, text_y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2, cv2.LINE_AA)
        
        frame_idx += 1
        
        # 프레임 표시
        # cv2.imshow("YOLO Detection", frame)
        
        # 'q' 키로 종료
        # if cv2.waitKey(1) & 0xFF == ord('q'):
            # break
    
    # cv2.destroyAllWindows()
    return events