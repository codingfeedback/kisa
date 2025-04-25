"""
add bottom UI

"""


import os
from PySide2.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QVBoxLayout, QHBoxLayout, QLabel,
    QApplication, QDesktopWidget
)

from PySide2.QtCore import QTimer, Qt
from PySide2.QtGui import QImage, QPixmap, QKeyEvent
import sys
import argparse
import numpy as np
from ultralytics import YOLO
import cv2
import tkinter as tk

import logging
logging.getLogger("ultralytics").setLevel(logging.WARNING)

unique_area_ids = set()


# ─── HELPERS ────────────────────────────────────────────────────────────────────


# def get_screen_size():
#     root = tk.Tk(); root.withdraw()
#     w, h = root.winfo_screenwidth(), root.winfo_screenheight()
#     root.destroy()
#     return w, h

def get_screen_size():
    screen = QDesktopWidget().screenGeometry()
    return screen.width(), screen.height()

def frac_to_pixels(frac, w, h):
    x1,y1,x2,y2 = frac
    return int(x1*w), int(y1*h), int(x2*w), int(y2*h)

# ─── CONFIG ────────────────────────────────────────────────────────────────────

cv2.setLogLevel(1)
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"
MODEL_PATH = "../weights/person_face_yolo11m.pt"
RTSP_URL   = "rtsp://admin:admin%233333@172.30.1.102:554/Streaming/Channels/102"

# “Material” palette
PALETTE = {
    "person_rgb": "#1ABC9C",  # teal
    "face_rgb":   "#E67E22",  # orange
    "area1_rgb":  "#9B59B6",  # purple
    "area2_rgb":  "#F1C40F",  # yellow
}
# BGR for OpenCV
PERSON_COLOR = tuple(int(PALETTE["person_rgb"][i+1:i+3],16) for i in (4,2,0))
FACE_COLOR   = tuple(int(PALETTE["face_rgb"][i+1:i+3],16)   for i in (4,2,0))
AREA1_COLOR  = tuple(int(PALETTE["area1_rgb"][i+1:i+3],16)  for i in (4,2,0))
AREA2_COLOR  = tuple(int(PALETTE["area2_rgb"][i+1:i+3],16)  for i in (4,2,0))

ROI1 = (0.05,0.05,0.45,0.85)
ROI2 = (0.55,0.05,0.95,0.85)

FONT     = cv2.FONT_HERSHEY_SIMPLEX
FSCALE   = 0.7
FTHICK   = 2
LINE_AA  = cv2.LINE_AA

Area_A1_Polygon = np.array()



# ─── STATE ─────────────────────────────────────────────────────────────────────

# for compact person IDs
person_id_map  = {}
next_person_id = 1

area1_seen   = set()
crossed_ids  = set()
area1_ids    = set()
area2_ids    = set()
transit_cnt  = 0

# ─── DRAWING ───────────────────────────────────────────────────────────────────

def draw_person(frame, box):
    global next_person_id
    orig_id = int(box.id)
    # assign a small ID if new
    if orig_id not in person_id_map:
        person_id_map[orig_id] = next_person_id
        next_person_id += 1
    sid = person_id_map[orig_id]

    x1,y1,x2,y2 = map(int, box.xyxy.cpu().numpy()[0])
    color,t     = PERSON_COLOR,2
    L           = int(min(x2-x1, y2-y1)*0.2)

    # translucent fill
    roi = frame[y1:y2, x1:x2].copy()
    cv2.rectangle(roi,(0,0),(x2-x1,y2-y1), color, -1)
    frame[y1:y2, x1:x2] = cv2.addWeighted(roi,0.2, frame[y1:y2, x1:x2],0.8,0)

    # soft glow
    off,alpha = t*2, 0.12
    y1e,y2e   = max(0,y1-off), min(frame.shape[0],y2+off)
    x1e,x2e   = max(0,x1-off), min(frame.shape[1],x2+off)
    roi2      = frame[y1e:y2e, x1e:x2e].copy()
    cv2.rectangle(roi2,
        (x1-x1e, y1-y1e),
        (x2-x1e, y2-y1e),
        color, t*3, LINE_AA)
    frame[y1e:y2e, x1e:x2e] = cv2.addWeighted(roi2,alpha,
                                            frame[y1e:y2e, x1e:x2e],1-alpha,0)

    # core + corners
    cv2.rectangle(frame,(x1,y1),(x2,y2), color, t, LINE_AA)
    for dx,dy in [(1,1),(-1,1),(1,-1),(-1,-1)]:
        cx = x1 if dx>0 else x2
        cy = y1 if dy>0 else y2
        cv2.line(frame,(cx,cy),(cx+dx*L,cy), color, t, LINE_AA)
        cv2.line(frame,(cx,cy),(cx,cy+dy*L), color, t, LINE_AA)
        d = int(L*0.6)
        cv2.line(frame,(cx,cy+dy*d),(cx+dx*d,cy), color, t, LINE_AA)

    # ID pill
    label = f"P{sid}"
    (wt,ht),_ = cv2.getTextSize(label,FONT,0.6,2)
    px,py     = 12,7
    rx1,ry1   = x1, y1-ht-2*py
    rx2,ry2   = x1+wt+2*px, y1
    cv2.rectangle(frame,(rx1,ry1),(rx2,ry2), color, -1, LINE_AA)
    cv2.putText(frame,label,(x1+px,y1-py),
                FONT,0.6,(255,255,255),2,LINE_AA)

def draw_face(frame, box):
    x1,y1,x2,y2 = map(int, box.xyxy.cpu().numpy()[0])
    cv2.rectangle(frame,(x1,y1),(x2,y2), FACE_COLOR,2,LINE_AA)

def update_counts(boxes, shape):
    global transit_cnt
    w,h   = shape[1], shape[0]
    c1,c2 = set(), set()
    a1    = frac_to_pixels(ROI1, w,h)
    a2    = frac_to_pixels(ROI2, w,h)

    for b in boxes:
        if int(b.cls)!=0 or b.id is None:
            continue
        orig_id = int(b.id)

        x1,y1,x2,y2 = map(int, b.xyxy.cpu().numpy()[0])
        cx,cy       = (x1+x2)//2, (y1+y2)//2

        in1 = a1[0]<=cx<=a1[2] and a1[1]<=cy<=a1[3]
        in2 = a2[0]<=cx<=a2[2] and a2[1]<=cy<=a2[3]

        if in1:
            area1_ids.add(orig_id)
            c1.add(orig_id)
        if in2:
            area2_ids.add(orig_id)
            c2.add(orig_id)
            if orig_id in area1_ids and orig_id not in crossed_ids:
                transit_cnt += 1
                crossed_ids.add(orig_id)

        # **first time this person enters either area → count unique**
        if (in1 or in2) and orig_id not in unique_area_ids:
            unique_area_ids.add(orig_id)

    area1_ids.clear(); area1_ids.update(c1)
    area2_ids.clear(); area2_ids.update(c2)


# ─── QT GUI ────────────────────────────────────────────────────────────────────

class MainWindow(QMainWindow):
    def __init__(self, src, args=None):
        super().__init__()
        self.device = "cuda" if args is None else args.device
        
        self.stream = YOLO(MODEL_PATH).track(
            source=src, classes=[0,1], imgsz=640,
            # conf=0.5, device="cuda", persist=True, stream=True
            conf=0.5, device=self.device, persist=True, stream=True
        )

        # video widget
        self.video = QLabel(alignment=Qt.AlignCenter)
        self.video.setStyleSheet("background: #2C3E50;")  # dark slate

        # stats bar
        bar = QHBoxLayout()
        self.pills = []
        for label, key in [
            ("Area 1", "area1_rgb"),
            ("Area 2", "area2_rgb"),
            ("Unique", "person_rgb"),
            ("1→2 Moves", "face_rgb")
        ]:
            lbl = QLabel(label)
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet(f"""
                background-color: {PALETTE[key]};
                color: white;
                border-radius: 14px;
                padding: 8px 16px;
                font: 600 15px 'Helvetica';
            """)
            self.pills.append(lbl)
            bar.addWidget(lbl)
        statsW = QWidget(); statsW.setLayout(bar)

        # layout
        container = QWidget()
        vlay = QVBoxLayout(container)
        vlay.setContentsMargins(10,10,10,10)
        vlay.addWidget(self.video, 9)
        vlay.addWidget(statsW, 1)
        self.setCentralWidget(container)

        sw,sh = get_screen_size()
        self.resize(sw, int(sh*0.9))
        self.setWindowTitle("Modern Tracking UI")

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(30)

    def update_frame(self):
        try:
            res = next(self.stream)
        except StopIteration:
            self.timer.stop()
            return

        frame = res.orig_img
        update_counts(res.boxes, frame.shape)

        # draw ROIs
        a1 = frac_to_pixels(ROI1, *frame.shape[1::-1])
        a2 = frac_to_pixels(ROI2, *frame.shape[1::-1])
        cv2.rectangle(frame,(a1[0],a1[1]),(a1[2],a1[3]),AREA1_COLOR,4,LINE_AA)
        cv2.rectangle(frame,(a2[0],a2[1]),(a2[2],a2[3]),AREA2_COLOR,4,LINE_AA)

        # draw detections
        for b in res.boxes:
            if int(b.cls)==0:
                draw_person(frame, b)
            else:
                draw_face(frame, b)

        # update stats
        unique_in_areas = area1_ids.union(area2_ids)
        stats = [
            f"Area 1: {len(area1_ids)}",
            f"Area 2: {len(area2_ids)}",
            f"Unique: {len(unique_area_ids)}",
            f"1→2 Moves: {transit_cnt}"
        ]     
        for lbl, txt in zip(self.pills, stats):
            lbl.setText(txt)

        # display
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h,w,ch = rgb.shape
        img = QImage(rgb.data, w,h, ch*w, QImage.Format_RGB888)
        pix = QPixmap.fromImage(img).scaled(
            self.video.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        self.video.setPixmap(pix)
        
    def keyPressEvent(self, event: QKeyEvent):
        if event.key() in [Qt.Key_Escape, Qt.Key_Q]:
            self.close()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--camera", action="store_true")
    group.add_argument("--video",   type=str)
    
    parser.add_argument("--device", default="cuda", type=str, help="Device to run inference on")
    args = parser.parse_args()

    src = RTSP_URL if args.camera else args.video
    win = MainWindow(src, args)
    win.show()
    sys.exit(app.exec_())
