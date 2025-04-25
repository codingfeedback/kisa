"""
add Area stay Time
"""


import os
import sys
import time
import cv2
import numpy as np
import tkinter as tk
from ultralytics import YOLO
import argparse
from PySide2.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel
from PySide2.QtCore    import QTimer, Qt
from PySide2.QtGui     import QImage, QPixmap

# ─── HELPERS ─────────────────────────────────────────────────────────────────
def get_screen_size():
    root = tk.Tk(); root.withdraw()
    w, h = root.winfo_screenwidth(), root.winfo_screenheight()
    root.destroy()
    return w, h

def frac_to_pixels(frac, w, h):
    x1,y1,x2,y2 = frac
    return int(x1*w), int(y1*h), int(x2*w), int(y2*h)

# ─── CONFIG ───────────────────────────────────────────────────────────────────
cv2.setLogLevel(1)
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"
MODEL_PATH = "person_face_yolo11m.pt"
RTSP_URL   = "rtsp://admin:admin%233333@172.30.1.102:554/Streaming/Channels/102"

# Colors (BGR)
PERSON_COLOR = (60,179,113)
FACE_COLOR   = (0,215,255)
AREA1_COLOR  = (45, 85,135)
AREA2_COLOR  = (135,45, 85)

# Normalized ROIs
ROI1 = (0.05, 0.05, 0.45, 0.85)
ROI2 = (0.55, 0.05, 0.95, 0.85)

# Drawing constants
FONT     = cv2.FONT_HERSHEY_SIMPLEX
FSCALE   = 0.6
FTHICK   = 2
LINE_AA  = cv2.LINE_AA

# ─── STATE ─────────────────────────────────────────────────────────────────────
# Map raw track ID → display ID
person_id_map  = {}
next_person_id = 1

# For each display ID, track time spent
# times[disp_id] = {
#    'area1_acc': total seconds accumulated,
#    'area1_entry': timestamp when they entered (or None),
#    'area2_acc', 'area2_entry'
# }
times = {}

# ─── DRAWING ───────────────────────────────────────────────────────────────────
def draw_person(frame, box):
    global next_person_id
    raw_id = int(box.id)
    # assign a small ID
    if raw_id not in person_id_map:
        person_id_map[raw_id] = next_person_id
        times[next_person_id] = {
            'area1_acc':0.0, 'area1_entry':None,
            'area2_acc':0.0, 'area2_entry':None
        }
        next_person_id += 1
    disp_id = person_id_map[raw_id]

    x1,y1,x2,y2 = map(int, box.xyxy.cpu().numpy()[0])
    color,t     = PERSON_COLOR,2
    # draw fill, glow, corners omitted here for brevity—just draw rectangle:
    cv2.rectangle(frame,(x1,y1),(x2,y2), color, t, LINE_AA)

    # compute label (times)
    rec = times[disp_id]
    # elapsed (if currently in area, add now-entry)
    now = time.time()
    a1 = rec['area1_acc'] + (now - rec['area1_entry'] if rec['area1_entry'] else 0)
    a2 = rec['area2_acc'] + (now - rec['area2_entry'] if rec['area2_entry'] else 0)
    label = f"P{disp_id}  A1:{int(a1)}s  A2:{int(a2)}s"
    (wT,hT),_ = cv2.getTextSize(label,FONT,FSCALE,FTHICK)
    # decide to draw above or below box
    pad = 4
    if y1 - hT - 2*pad > 0:
        ly = y1 - pad
        ty = y1 - hT - pad
    else:
        ly = y2 + hT + pad
        ty = y2 + hT + pad - hT
    # background
    cv2.rectangle(frame,(x1,ty-2),(x1+wT, ly+2), color, -1, LINE_AA)
    # text
    cv2.putText(frame,label,(x1,ly),FONT,FSCALE,(255,255,255),FTHICK,LINE_AA)

def update_timers(boxes, shape):
    """For each person box, update entry/exit timestamps for area1 & area2."""
    H,W = shape[0], shape[1]
    a1x1,a1y1,a1x2,a1y2 = frac_to_pixels(ROI1, W,H)
    a2x1,a2y1,a2x2,a2y2 = frac_to_pixels(ROI2, W,H)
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
        cx,cy = (x1+x2)//2, (y1+y2)//2
        in1 = a1x1<=cx<=a1x2 and a1y1<=cy<=a1y2
        in2 = a2x1<=cx<=a2x2 and a2y1<=cy<=a2y2

        # area1
        if in1:
            if rec['area1_entry'] is None:
                rec['area1_entry'] = now
        else:
            if rec['area1_entry'] is not None:
                # exited
                rec['area1_acc'] += now - rec['area1_entry']
                rec['area1_entry'] = None

        # area2
        if in2:
            if rec['area2_entry'] is None:
                rec['area2_entry'] = now
        else:
            if rec['area2_entry'] is not None:
                rec['area2_acc'] += now - rec['area2_entry']
                rec['area2_entry'] = None

        seen.add(raw)

    # for any person not seen this frame, finalize their timers if they were in an area
    for raw, disp in person_id_map.items():
        if raw not in seen:
            rec = times[disp]
            if rec['area1_entry']:
                rec['area1_acc'] += now - rec['area1_entry']
                rec['area1_entry'] = None
            if rec['area2_entry']:
                rec['area2_acc'] += now - rec['area2_entry']
                rec['area2_entry'] = None

# ─── QT GUI ────────────────────────────────────────────────────────────────────
class MainWindow(QMainWindow):
    def __init__(self, src):
        super().__init__()
        self.stream = YOLO(MODEL_PATH).track(
            source=src, classes=[0,1], imgsz=640,
            conf=0.5, device="cuda", persist=True, stream=True
        )

        # video display
        self.video = QLabel(alignment=Qt.AlignCenter)
        self.video.setStyleSheet("background:#2C3E50;")

        # layout
        w = QWidget(); v = QVBoxLayout(w)
        v.setContentsMargins(0,0,0,0)
        v.addWidget(self.video)
        self.setCentralWidget(w)

        sw,sh = get_screen_size()
        self.resize(sw, int(sh*0.9))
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
        # draw ROIs
        a1 = frac_to_pixels(ROI1, *frame.shape[1::-1])
        a2 = frac_to_pixels(ROI2, *frame.shape[1::-1])
        cv2.rectangle(frame, (a1[0],a1[1]), (a1[2],a1[3]), AREA1_COLOR, 3, LINE_AA)
        cv2.rectangle(frame, (a2[0],a2[1]), (a2[2],a2[3]), AREA2_COLOR, 3, LINE_AA)
        # draw boxes & timers
        for b in res.boxes:
            if int(b.cls)==0:
                draw_person(frame, b)
            else:
                # simple face box
                x1,y1,x2,y2 = map(int, b.xyxy.cpu().numpy()[0])
                cv2.rectangle(frame,(x1,y1),(x2,y2), FACE_COLOR,2,LINE_AA)

        # show
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h,w,ch = rgb.shape
        img = QImage(rgb.data, w,h, ch*w, QImage.Format_RGB888)
        pix = QPixmap.fromImage(img).scaled(self.video.size(),
            Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.video.setPixmap(pix)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    parser = argparse.ArgumentParser()
    g = parser.add_mutually_exclusive_group(required=True)
    g.add_argument("--camera", action="store_true")
    g.add_argument("--video",   type=str)
    args = parser.parse_args()

    src = RTSP_URL if args.camera else args.video
    win = MainWindow(src)
    win.show()
    sys.exit(app.exec_())
