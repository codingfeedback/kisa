# utils.py ── 공통 상수 · 기하 계산 · 그리기 함수
import cv2
import numpy as np
import time
import os
import xml.etree.ElementTree as ET
from shapely.geometry import Polygon, LineString, Point

# ─── CONFIG ────────────────────────────────
AREA1_FLOOR_CLR = (102, 0, 255)
AREA1_TOP_CLR   = (72, 0, 180)
AREA2_FLOOR_CLR = (0, 255, 215)
AREA2_TOP_CLR   = (0, 180, 150)
PERSON_CLR      = (0, 255, 140)
PERSON_IN_A1    = (255, 0, 128)
FACE_CLR        = (0, 255, 255)

NEON_ALPHA   = 0.18
POLY_RAISE   = 100
FONT         = cv2.FONT_HERSHEY_SIMPLEX
FSCALE, FTHICK, LINE_AA = 1.2, 1, cv2.LINE_AA
TRACK_COLORS = [(255,0,0),(0,255,0),(0,0,255),(255,255,0),
                (255,0,255),(0,255,255),(128,0,255),(255,128,0),
                (0,255,128),(128,255,0)]


###sample test
Area = np.array([[3000,600],[1000,2000],[3800,2000],[3800,600]],np.int32)

def raise_poly(poly, dy):
    top = poly.copy(); top[:,1] -= dy; return top

Top_A = raise_poly(Area, POLY_RAISE)

def get_faces(floor, top):
    n=len(floor); faces=[floor, top]
    for i in range(n):
        j=(i+1)%n
        faces.append(np.array([floor[i],floor[j],top[j],top[i]]))
    return faces


Faces_A = get_faces(Area, Top_A)

# ─── 헬퍼 ───────────────────────────────────
def neon_fill(frame, poly, color, alpha=NEON_ALPHA):
    ov=frame.copy(); cv2.fillPoly(ov,[poly],color); return cv2.addWeighted(ov,alpha,frame,1-alpha,0)

def draw_area_prisms(frame):
    for f in Faces_A: frame=neon_fill(frame,f,AREA1_FLOOR_CLR,0.08)
    cv2.polylines(frame,[Area],True,AREA1_FLOOR_CLR,2,LINE_AA)
    cv2.polylines(frame,[Top_A],True,AREA1_TOP_CLR,2,LINE_AA)
    return frame

def format_ms(sec):
    m=int(sec//60); s=int(sec%60); ms=int((sec-int(sec))*1000)
    return f"{m:02}:{s:02}.{ms:03}"

def is_inside(poly, x, y):
    return cv2.pointPolygonTest(poly,(x,y),False)>=0

def parse_map_file(map_file):
    """
    map파일에서 영역정보 불러와서 numpy배열로 변환
    """
    if not os.path.exists(map_file):
        print(f"[ERROR] 파일이 존재하지 않음: {map_file}")
        return None, None
    
    try:
        tree = ET.parse(map_file)
        root = tree.getroot()
    except Exception as e:
        print(f"[ERROR] XML 파싱 실패: {e}")
        return None, None
    
    areas = []
    area_types = []

    for area in root.findall('.//DetectArea') + root.findall('.//Loitering') + root.findall('.//Intrusion') \
                                + root.findall('.//PeopleCountingA') + root.findall('.//PeopleCountingB') \
                                + root.findall('.//Queueing'):
        
        if area.tag in ['PeopleCountungA', 'PeopleCountingB']:
            model_type = "COUNT"
        else:
            model_type = "NORMAL"

        points = []
        for point in area.findall('Point'):
            if point.text and ',' in point.text:
                try:
                    x, y = map(int, point.text.strip().split(','))
                    points.append([x, y])
                except Exception as e:
                    print(f"[WARNING] 좌표 파싱 실패: '{point.text}' → {e}")
        if points:
            areas.append(np.array(points))
            area_types.append(area.tag)
    
    return areas, area_types, model_type

# IOU 방식
def calculate_intersection_ratio(bbox, polygon_points):
    # bbox: [x1, y1, x2, y2]
    # polygon_points: np.array([[x, y], ...]) 또는 list of [x, y]
    
    # 바운딩 박스를 Polygon으로 변환
    x1, y1, x2, y2 = bbox
    bbox_poly = Polygon([
        (x1, y1),
        (x2, y1),
        (x2, y2),
        (x1, y2)
    ])
    
    # polygon_points를 Polygon으로 변환
    area_poly = Polygon(polygon_points)
    
    # 교차 영역 계산
    intersection = bbox_poly.intersection(area_poly)
    intersection_area = intersection.area
    
    # bbox 면적 계산
    bbox_area = bbox_poly.area
    if bbox_area == 0:
        return 0.0
    
    # 겹치는 비율 계산 (바운딩 박스 대비)
    return intersection_area / bbox_area
    
def determine_bbox_movement_with_crossing(area, bbox_prev, bbox_curr):
    """
    bbox가 폴리곤 영역(area)에 대해 외부 → 내부로 진입했는지,
    내부 → 외부로 이탈했는지 판단하여 flag 반환

    Returns:
        'enter': 외부 → 내부로 진입
        'exit' : 내부 → 외부로 이탈
        None   : 상태 변화 없음
    외부에서 내부로 진입했을때만 "진입"으로 판단
    내부에서 id switching시 여러번 알람을 울리는것을 방지하기 위함
    """
    if bbox_prev is None:
        return None

    def center(bbox):
        x1, y1, x2, y2 = bbox
        return ((x1 + x2) / 2, (y1 + y2) / 2)
    
    c_prev = center(bbox_prev)
    c_curr = center(bbox_curr)

    # 이전 bbox와 현재 bbox의 중심점을 연결해서 Line을 생성
    # movement line이 area와 교차하였는지 검증하기 위함.
    movement_line = LineString([c_prev, c_curr])
    poly = Polygon(area)

    # "이전" bbox의 중심점이 area에 포함이 안됐고, "현재" bbox의 중심점이 area에 포함된 상태에서 
    # movement_line이 area의 한 변과 교차했다면 "enter" 로 판단
    # 반대로 "이전" bbox의 줌심점이 area에 포함된 상태에서 "현재" bbox의 중심점이 area에 포함이 안돼있는 상태라면
    # movement_line이 area의 한 변과 교차 했더라도 "enter" 로 판단하지 않음
    was_inside = poly.contains(Point(c_prev))
    is_inside = poly.contains(Point(c_curr))
    intersects = movement_line.intersects(poly)

    if not was_inside and is_inside and intersects:
        return 'enter'
    elif was_inside and not is_inside and intersects:
        return 'exit'
    return None

# area 중간 세로선에 cross됐는지 안됐는지 찾기
def except_situation_func(area, bbox_prev, bbox_curr):
    def center(bbox):
        if bbox is None:
            return None
        x1, y1, x2, y2 = bbox
        return ((x1 + x2) / 2, (y1 + y2) / 2)
    
    c_prev = center(bbox_prev)
    c_curr = center(bbox_curr)

    polygon = Polygon(area)
    centroid = polygon.centroid
    mid_x = int(centroid.x)
    mid_y = int(centroid.y)

    top_y = int(min(area[:, 1]))
    bottom_y = int(max(area[:, 1]))

    line = [(mid_x, top_y), (mid_x, bottom_y)]
    vertical_line = LineString(line)

    movement_line = LineString([c_prev, c_curr])

    if movement_line.intersects(vertical_line):
        return True
    else:
        return False