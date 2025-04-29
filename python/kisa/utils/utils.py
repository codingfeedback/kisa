# utils.py ── 공통 상수 · 기하 계산 · 그리기 함수
import cv2
import numpy as np
import time
import os
import xml.etree.ElementTree as ET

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

# ─── 영역 폴리곤 ─────────────────────────────
Area_A1 = np.array([[0,100],[0,200],[100,100],[100,200]],np.int32)
Area_A2 = np.array([[250,500],[250,700],[500,700],[500,900]],np.int32)

###sample test
# Area_A2 = np.array([[3000,600],[1000,2000],[3800,2000],[3800,600]],np.int32)

def raise_poly(poly, dy):
    top = poly.copy(); top[:,1] -= dy; return top

Top_A1 = raise_poly(Area_A1, POLY_RAISE)
Top_A2 = raise_poly(Area_A2, POLY_RAISE)

def get_faces(floor, top):
    n=len(floor); faces=[floor, top]
    for i in range(n):
        j=(i+1)%n
        faces.append(np.array([floor[i],floor[j],top[j],top[i]]))
    return faces

Faces_A1 = get_faces(Area_A1, Top_A1)
Faces_A2 = get_faces(Area_A2, Top_A2)

# ─── 헬퍼 ───────────────────────────────────
def neon_fill(frame, poly, color, alpha=NEON_ALPHA):
    ov=frame.copy(); cv2.fillPoly(ov,[poly],color); return cv2.addWeighted(ov,alpha,frame,1-alpha,0)

def draw_area_prisms(frame):
    for f in Faces_A1: frame=neon_fill(frame,f,AREA1_FLOOR_CLR,0.08)
    cv2.polylines(frame,[Area_A1],True,AREA1_FLOOR_CLR,2,LINE_AA)
    cv2.polylines(frame,[Top_A1],True,AREA1_TOP_CLR,2,LINE_AA)
    for f in Faces_A2: frame=neon_fill(frame,f,AREA2_FLOOR_CLR,0.08)
    cv2.polylines(frame,[Area_A2],True,AREA2_FLOOR_CLR,2,LINE_AA)
    cv2.polylines(frame,[Top_A2],True,AREA2_TOP_CLR,2,LINE_AA)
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
        print("ERROR")
        return None
    
    tree = ET.parse(map_file)
    root = tree.getroot()
    
    areas = []
    area_types = []

    # DetectArea와 Loitering만 처리
    for area in root.findall('.//DetectArea') + root.findall('.//Loitering') + root.findall('.//Intrusion'):
        points = []
        for point in area.findall('Point'):
            x, y = map(int, point.text.split(','))
            points.append([x, y])
        areas.append(np.array(points))
        area_types.append(area.tag)  # 영역 타입은 태그 이름으로 설정
    
    return areas, area_types
    
