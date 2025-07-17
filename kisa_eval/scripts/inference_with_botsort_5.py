"""
1. merged mithun's code and khd code
2. last modify from team leader

"""
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

import os
import sys
import time
import cv2
import numpy as np
from ultralytics import YOLO
import argparse
from PySide2.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QVBoxLayout, QHBoxLayout, QLabel,
    QApplication, QDesktopWidget
)

from PySide2.QtCore    import QTimer, Qt
from PySide2.QtGui     import QImage, QPixmap, QKeyEvent, QGuiApplication
import logging
logging.getLogger("ultralytics").setLevel(logging.WARNING)
# ─── HELPERS ─────────────────────────────────────────────────────────────────
# def get_screen_size():
#     root = tk.Tk(); root.withdraw()
#     w, h = root.winfo_screenwidth(), root.winfo_screenheight()
#     root.destroy()
#     return w, h

def get_screen_size():
    screen = QGuiApplication.primaryScreen().geometry()
    return screen.width(), screen.height()

def frac_to_pixels(frac, w, h):
    x1,y1,x2,y2 = frac
    return int(x1*w), int(y1*h), int(x2*w), int(y2*h)

def is_inside_polygon(polygon, x, y):
    return cv2.pointPolygonTest(polygon, (x, y), False) >= 0

# make up the surface ( bottom, top, side faces)
def get_faces(floor, top):
    faces = []
    n = len(floor)
    # bottom
    faces.append(floor)
    # top
    faces.append(top)
    # side
    for i in range(n):
        next_i = (i + 1) % n
        side = np.array([
            floor[i],
            floor[next_i],
            top[next_i],
            top[i]
        ])
        faces.append(side)
    return faces

def raised(poly,dy):
    top=poly.copy(); top[:,1]-=dy; return top

# ─── CONFIG ───────────────────────────────────────────────────────────────────
cv2.setLogLevel(1)
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"
# MODEL_PATH = "../weights/person_face_yolo11m.pt"
# MODEL_PATH = r"../weights/172.30.1.13/yolo11m_coco_bdd_llv_robo_epoch24.pt"
MODEL_PATH = r"../../python/kisa/weights/250609_last_large_withoutcoco.pt"
# RTSP_URL   = "rtsp://admin:admin%233333@192.168.1.1:554/Streaming/Channels/102"
RTSP_URL   = "rtsp://admin:admin%233333@172.30.1.109:554/Streaming/Channels/102"
# RTSP_URL   = "rtsp://admin:admin%233333@172.30.1.104:554/live/ch00_0"



# UI Colours (BGR) – fresh, high‑contrast neon palette
AREA1_CLR_FLOOR = (102,   0, 255)   # electric violet
AREA1_CLR_TOP   = ( 72,   0, 180)   # darker violet
AREA2_CLR_FLOOR = (  0, 255, 215)   # fluorescent aqua
AREA2_CLR_TOP   = (  0, 180, 150)   # darker aqua
PERSON_BASE_CLR = (  0, 255, 140)   # neon green
PERSON_IN_A1    = (255,   0, 128)   # hot pink when inside A1
FACE_CLR        = (  0, 255, 255)   # bright cyan‑yellow

NEON_ALPHA      = 0.18              # overlay opacity (slightly subtler)
POLY_RAISE      = 100               # 3‑D prism height

MISSING_THRESH = 30 # grace period for missing frames
ENTER_THRESH = 6    # require 3 full frames inside before counting an “IN”

# Area_A1_Polygon = np.array([
#     [0, 2160],
#     [0, 1650],
#     [1500, 1425],
#     [3475, 2160]
# ], dtype=np.int32)

# Area_A2_Polygon = np.array([
#     [3675, 2160], # left bottom
#     [1716, 1374], # left top
#     [2900, 1218],  # right top
#     [3833, 1456]
# ], dtype=np.int32)

# Top_Polygon_Area_A1 = raised(Area_A1_Polygon, POLY_RAISE)
# Top_Polygon_Area_A2 = raised(Area_A2_Polygon, POLY_RAISE)
# Area1_faces = get_faces(Area_A1_Polygon, Top_Polygon_Area_A1)
# Area2_faces = get_faces(Area_A2_Polygon, Top_Polygon_Area_A2)

### ROI clockwise ###
Area_A_Polygon = np.array([
    [0, 1400], # left bottom
    [800, 1000], # left top
    [2900, 1100],  # right top
    [2100, 2000]   # right bottom
], dtype=np.int32)

Area_B_Polygon = np.array([
    [0, 2160], # left bottom
    [0, 1400], # left top
    [2100, 2000],  # right top
    [2000, 2160]   # right bottom
], dtype=np.int32)


### 3D prism ###
# Top_Polygon_Area_A = raised(Area_A_Polygon, POLY_RAISE)
# AreaA_faces = get_faces(Area_A_Polygon, Top_Polygon_Area_A)
AreaA_faces = [Area_A_Polygon]

# Top_Polygon_Area_B = raised(Area_B_Polygon, POLY_RAISE)
# AreaB_faces = get_faces(Area_B_Polygon, Top_Polygon_Area_B)
AreaB_faces = [Area_B_Polygon]

# Drawing constants
FONT     = cv2.FONT_HERSHEY_SIMPLEX
FSCALE   = 1.2
FTHICK   = 1
LINE_AA  = cv2.LINE_AA

area1_status = {"in": 0, "out": 0, "now": set()}
area2_status = {"in": 0, "out": 0, "now": set()}

# Define 10 distinct colors (BGR format)
TRACK_COLORS = [
    (255, 0, 0),    # Red
    (0, 255, 0),    # Green
    (0, 0, 255),    # Blue
    (255, 255, 0),  # Cyan
    (255, 0, 255),  # Magenta
    (0, 255, 255),  # Yellow
    (128, 0, 255),  # Purple
    (255, 128, 0),  # Orange
    (0, 255, 128),  # Lime
    (128, 255, 0)   # Spring Green
]

# ─── STATE ─────────────────────────────────────────────────────────────────────
# Map raw track ID → display ID
person_id_map  = {}
next_person_id = 1

# For tracking points
points_history = {}  # {disp_id: [(x, y, timestamp), ...]}

# For each display ID, track time spent
# times[disp_id] = {
#    'area1_acc': total seconds accumulated,
#    'area1_entry': timestamp when they entered (or None),
#    'area2_acc', 'area2_entry'
# }
times = {}

# ─── DRAWING ───────────────────────────────────────────────────────────────────
def neon_fill(frame,poly,color,alpha=NEON_ALPHA):
    overlay=frame.copy(); cv2.fillPoly(overlay,[poly],color)
    return cv2.addWeighted(overlay,alpha,frame,1-alpha,0)

def draw_area_prisms(frame):
    # for f in Area1_faces: frame=neon_fill(frame,f,AREA1_CLR_FLOOR,0.08)
    # cv2.polylines(frame,[Area_A1_Polygon],True,AREA1_CLR_FLOOR,2,LINE_AA)
    # cv2.polylines(frame,[Top_Polygon_Area_A1],True,AREA1_CLR_TOP,2,LINE_AA)

    # for f in Area2_faces: frame=neon_fill(frame,f,AREA2_CLR_FLOOR,0.08)
    # cv2.polylines(frame,[Area_A2_Polygon],True,AREA2_CLR_FLOOR,2,LINE_AA)
    # cv2.polylines(frame,[Top_Polygon_Area_A2],True,AREA2_CLR_TOP,2,LINE_AA)

    for f in AreaA_faces: frame=neon_fill(frame,f,AREA1_CLR_FLOOR,0.08)
    cv2.polylines(frame,[Area_A_Polygon],True,AREA1_CLR_FLOOR,2,LINE_AA)
    # cv2.polylines(frame,[Top_Polygon_Area_A],True,AREA1_CLR_TOP,2,LINE_AA)

    for f in AreaB_faces: frame=neon_fill(frame,f,AREA2_CLR_FLOOR,0.08)
    cv2.polylines(frame,[Area_B_Polygon],True,AREA2_CLR_FLOOR,2,LINE_AA)
    # cv2.polylines(frame,[Top_Polygon_Area_B],True,AREA2_CLR_TOP,2,LINE_AA)
    return frame

def format_duration_ms(seconds):
    minutes = int(seconds // 60)
    sec = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{minutes:02}:{sec:02}.{millis:03}"

def draw_3d_box(frame,x1,y1,x2,y2,color):
    depth=40
    base=np.array([[x1,y1],[x2,y1],[x2,y2],[x1,y2]])
    top=base.copy(); top[:,0]-=depth; top[:,1]-=depth
    for p,t in zip(base,top): cv2.line(frame,tuple(p),tuple(t),color,2,LINE_AA)
    cv2.polylines(frame,[base],True,color,2,LINE_AA)
    cv2.polylines(frame,[top],True,color,2,LINE_AA)
    glow=frame.copy(); cv2.rectangle(glow,(x1,y1),(x2,y2),color,-1)
    cv2.addWeighted(glow,0.15,frame,0.85,0,dst=frame)



def draw_person(frame, box):
    global next_person_id
    if box.id is None:
        print("[WARN] box.id is None. Skipping this box.")
        return
    raw_id = int(box.id)
    # assign a small ID
    if raw_id not in person_id_map:
        person_id_map[raw_id] = next_person_id
        times[next_person_id] = {
            'area1_acc':0.0, 'area1_entry':None,
            'area2_acc':0.0, 'area2_entry':None,
            'missed': 0, # count missed frames
            'inside1': 0,    # count consecutive frames in Area 1
            'inside2': 0,    # count consecutive frames in Area 2
        }
        points_history[next_person_id] = []
        next_person_id += 1
    disp_id = person_id_map[raw_id]

    x1,y1,x2,y2 = map(int, box.xyxy.cpu().numpy()[0])
    in1=cv2.pointPolygonTest(Area_A_Polygon,(x1,y2),False)>=0
    in2=cv2.pointPolygonTest(Area_B_Polygon,(x1,y2),False)>=0
    color = PERSON_IN_A1 if in1 else PERSON_BASE_CLR

    # Get bottom center point
    cx = (x1 + x2) // 2
    cy = y2 - 20
    now = time.time()

    # Add new point
    points_history[disp_id].append((cx, cy, now))

    # Remove old points (keep last 2 seconds)
    points_history[disp_id] = [
        (x, y, t) for x, y, t in points_history[disp_id]
        if now - t < 5.0
    ]

    # Get track color based on display ID (cycle through 10 colors)
    track_color = TRACK_COLORS[(disp_id - 1) % len(TRACK_COLORS)]

    # Draw lines between points
    for i in range(1, len(points_history[disp_id])):
        prev_x, prev_y, prev_t = points_history[disp_id][i-1]
        curr_x, curr_y, curr_t = points_history[disp_id][i]

        # Calculate alpha based on time
        alpha = 1.0 - (now - curr_t) / 5.0
        line_color = tuple(int(c * alpha) for c in track_color)

        # Draw line
        cv2.line(frame, (prev_x, prev_y), (curr_x, curr_y), line_color, 8, LINE_AA)

    # change to 3d style
    draw_3d_box(frame, x1, y1, x2, y2, color=color)

    # compute label (times)
    rec = times[disp_id]
    # elapsed (if currently in area, add now-entry)
    now = time.time()
    a1 = rec['area1_acc'] + (now - rec['area1_entry'] if rec['area1_entry'] else 0)
    a2 = rec['area2_acc'] + (now - rec['area2_entry'] if rec['area2_entry'] else 0)
    conf = float(box.conf) if hasattr(box, 'conf') else 0.0
    label = f"P{disp_id}\nA1:{format_duration_ms(a1)}s\nA2:{format_duration_ms(a2)}s"
    # label = f"P{disp_id} conf:{conf:.2f}\nA1:{format_duration_ms(a1)}s\nA2:{format_duration_ms(a2)}s"  ##confidence
    lines = label.split("\n")

    # measure each line
    sizes = [cv2.getTextSize(l, FONT, FSCALE, FTHICK)[0] for l in lines]
    wT = max(w for w, h in sizes)
    hT = sizes[0][1]                      # height of one line
    line_spacing = int(hT * 0.2)         # small gap between lines
    total_h = len(lines) * hT + (len(lines)-1) * line_spacing

    # decide where to draw
    pad = 4
    if y1 - total_h - 2*pad > 0:
        ty = y1 - total_h - pad
    else:
        ty = y2 + pad

    # background rectangle
    cv2.rectangle(
        frame,
        (x1, ty - pad),
        (x1 + wT + pad*2, ty + total_h + pad),
        color,
        -1,
        LINE_AA
    )

    # draw each line
    for i, text in enumerate(lines):
        y = ty + i*(hT + line_spacing) + hT
        cv2.putText(
            frame,
            text,
            (x1 + pad, y),
            FONT,
            FSCALE,
            (0,0,0),
            FTHICK+1,
            LINE_AA
        )

def update_timers(boxes, shape):
    """For each person box, update entry/exit timestamps for area1 & area2."""

    area1_status["now"].clear()
    area2_status["now"].clear()
    # # reset instantaneous in‐zone sets each frame
    # area1_status["in"].clear()
    # area2_status["in"].clear()
    H,W = shape[0], shape[1]
    now = time.time()


    seen = set()
    for box in boxes:
        if int(box.cls) != 0 or box.id is None:
            continue
        raw = int(box.id)
        disp = person_id_map.get(raw)
        if not disp:
            continue
        rec = times[disp]
        x1,y1,x2,y2 = map(int, box.xyxy.cpu().numpy()[0])
        cx,cy = x1, y2
        in1 = is_inside_polygon(Area_A_Polygon, cx, cy)
        in2 = is_inside_polygon(Area_B_Polygon, cx, cy)

        # area1
        if in1:
            rec['inside1'] += 1
            # only register the moment they first cross the threshold
            if rec['inside1'] >= ENTER_THRESH and rec['area1_entry'] is None:
                rec['area1_entry'] = now
                area1_status["in"] += 1
                rec['inside1'] = 0  # reset counter after entering

        else:
            rec['inside1'] = 0
            if rec['area1_entry'] is not None:
                # exited
                # they just walked out of Area 1
                rec['area1_acc'] += now - rec['area1_entry']
                rec['area1_entry'] = None
                area1_status["out"] += 1

        # area2
        if in2:
            rec['inside2'] += 1
            if rec['inside2'] >= ENTER_THRESH and rec['area2_entry'] is None:
                rec['area2_entry'] = now
                area2_status["in"] += 1
                rec['inside2'] = 0  # reset counter after entering
        else:
            rec['inside2'] = 0
            if rec['area2_entry'] is not None:
                rec['area2_acc'] += now - rec['area2_entry']
                rec['area2_entry'] = None
                area2_status["out"] += 1

        seen.add(raw)
        rec['missed'] = 0

    # snapshot previous frame's "now"
    prev_now1 = area1_status["now"].copy()
    prev_now2 = area2_status["now"].copy()


    # for any person not seen this frame, finalize their timers if they were in an area
    for raw, disp in person_id_map.items():
        rec = times[disp]
        if raw not in seen:
            rec['missed'] += 1
            if rec['missed'] < MISSING_THRESH:
                continue         # still within our grace period
             # only now do we finalize exit once they’ve been missing long enough:
            if rec['area1_entry'] is not None:
                rec['area1_acc'] += now - rec['area1_entry']
                rec['area1_entry'] = None
                area1_status["out"] += 1
            if rec['area2_entry'] is not None:
                rec['area2_acc'] += now - rec['area2_entry']
                rec['area2_entry'] = None
                area2_status["out"] += 1
            # reset missed so we only fire this once per real exit
            rec['missed'] = 0



    # update IN/OUT/NOW stats
    area1_status["now"].clear()
    area2_status["now"].clear()

    for disp_id, rec in times.items():
        # if rec["area1_acc"] > 0 or rec["area1_entry"]:
        #     #area1_status["in"].add(disp_id)
        # if rec["area2_acc"] > 0 or rec["area2_entry"]:
        #     area2_status["in"].add(disp_id)

        if rec["area1_entry"]:
            area1_status["now"].add(disp_id)
        # elif disp_id in prev_now1 and rec['missed'] >= MISSING_THRESH:
        #     area1_status["out"] += 1

        if rec["area2_entry"]:
            area2_status["now"].add(disp_id)
        # elif disp_id in prev_now2 and rec['missed'] >= MISSING_THRESH:
        #     area2_status["out"] += 1

# make up the surface ( bottom, top, side faces)
# def get_faces(floor, top):
#     faces = []
#     n = len(floor)
#     # bottom
#     faces.append(floor)
#     # top
#     faces.append(top)
#     # side
#     for i in range(n):
#         next_i = (i + 1) % n
#         side = np.array([
#             floor[i],
#             floor[next_i],
#             top[next_i],
#             top[i]
#         ])
#         faces.append(side)
#     return faces

# draw transparent surface
def draw_transparent_faces(frame, faces, color=(0, 255, 255), alpha=0.4):
    overlay = frame.copy()
    for face in faces:
        cv2.fillPoly(overlay, [face], color=color)
    return cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0)

# draw outline
def draw_outline(frame, floor, top):
    cv2.polylines(frame, [floor], True, (0, 255, 0), 2)
    cv2.polylines(frame, [top], True, (0, 255, 255), 2)
    for i in range(len(floor)):
        pt1 = tuple(floor[i])
        pt2 = tuple(top[i])
        cv2.line(frame, pt1, pt2, (255, 0, 0), 1)
    return frame

def draw_area_stats(frame, frame_width=1920):
    h = 90
    # cv2.rectangle(frame, (0, 0), (frame.shape[1], h), (0, 0, 0, 0.3), cv2.FILLED)  # black bar
    alpha = 0.3
    roi = frame[0:h, 0:frame.shape[1]].astype(np.float32)
    roi *= (1 - alpha)
    frame[0:h, 0:frame.shape[1]] = roi.astype(np.uint8)

    def section_text(area, name, x_offset, color=(255, 255, 255)):
        txt = (
            f"{name} [IN/OUT/NOW] :  "
            f"[{area['in']:02}/{area['out']:02}/{len(area['now']):02}]"
        )
        cv2.putText(frame, txt, (x_offset, 60), FONT, 2, color, 3, LINE_AA)
    offset = 30
    half_w = frame_width // 2

    section_text(area1_status, "Area1", offset, AREA1_CLR_FLOOR)
    section_text(area2_status, "Area2", half_w+offset, AREA2_CLR_FLOOR)

# ─── QT GUI ────────────────────────────────────────────────────────────────────
class MainWindow(QMainWindow):
    def __init__(self, src, args=None):
        super().__init__()
        self.device = "cuda" if args is None else args.device
        self.stream = YOLO(MODEL_PATH).track(
            source=src, classes=[0,1], imgsz=640,
            conf=0.45, device="cuda", persist=True, stream=True
            # conf=0.2, device=self.device, persist=True, stream=True
        )

        # video display
        self.video = QLabel(alignment=Qt.AlignCenter)
        self.video.setStyleSheet("background:#2C3E50;")

        # layout
        w = QWidget(); v = QVBoxLayout(w)
        v.setContentsMargins(0,0,0,0)
        v.addWidget(self.video)
        self.setCentralWidget(w)

        self.sw, self.sh = get_screen_size()
        self.resize(self.sw, int(self.sh*0.9))
        self.setWindowTitle("Tracking with Area Timers")

        self.timer = QTimer(self); self.timer.timeout.connect(self.next_frame)
        self.timer.start(30)

    def next_frame(self):
        try:
            res = next(self.stream)
        except StopIteration:
            self.timer.stop()
            return

        frame = res.orig_img
        # first update timers
        update_timers(res.boxes, frame.shape)
        frame = draw_area_prisms(frame)
        h, w, c = frame.shape
        # print(f"[INFO] Frame resolution: width {w} x height{h}, Channels: {c}")


        draw_area_stats(frame, frame.shape[1])

        # draw boxes & timers
        for b in res.boxes:
            if int(b.cls)==0:
                draw_person(frame, b)
            else:
                # simple face box
                x1,y1,x2,y2 = map(int, b.xyxy.cpu().numpy()[0])
                cv2.rectangle(frame,(x1,y1),(x2,y2), FACE_CLR,2,LINE_AA)

        # show
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h,w,ch = rgb.shape
        img = QImage(rgb.data, w,h, ch*w, QImage.Format_RGB888)
        pix = QPixmap.fromImage(img).scaled(self.video.size(),
            Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.video.setPixmap(pix)
    def keyPressEvent(self, event: QKeyEvent):
        if event.key() in [Qt.Key_Escape, Qt.Key_Q]:
            self.close()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    parser = argparse.ArgumentParser()
    g = parser.add_mutually_exclusive_group(required=True)
    g.add_argument("--camera", action="store_true")
    g.add_argument("--video",   type=str)

    parser.add_argument("--device", default="cuda", type=str, help="Device to run inference on")
    args = parser.parse_args()

    src = RTSP_URL if args.camera else args.video
    win = MainWindow(src, args)
    win.show()
    sys.exit(app.exec_())
