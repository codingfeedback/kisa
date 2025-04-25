"""
person's attribute add

"""

import os
import sys
import time
import cv2
import numpy as np
import tkinter as tk
from ultralytics import YOLO
import torch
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

def is_inside_polygon(polygon, x, y):
    return cv2.pointPolygonTest(polygon, (x, y), False) >= 0

def preprocess_image(image, resize=(224, 224)):
    # Make sure image is in RGB format (3 channels)
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    
    # Resize if needed
    if resize is not None:
        image = cv2.resize(image, resize)

    # Normalize using mean and std
    mean = (0.485, 0.456, 0.406)
    std = (0.229, 0.224, 0.225)
    normalized_img = (image / 255.0 - mean) / std

    # Convert NumPy array to PyTorch tensor
    img_tensor = torch.from_numpy(normalized_img).permute(2, 0, 1).float()

    return img_tensor

def sigmoid(x):
    return 1 / (1 + np.exp(-x))

def perform_inference(model, image):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    model.eval()

    predicted_results = []

    normalized_image = preprocess_image(image)
    normalized_image_tensor = normalized_image.to(device)
    normalized_image_tensor = normalized_image_tensor.unsqueeze(0)

    with torch.no_grad():
        output = model(normalized_image_tensor)

#    print(output)
    predicted_probs = output.cpu().numpy().astype(float)
    predicted_probs = sigmoid(predicted_probs)
    
    predicted_results = predicted_probs[0] > 0.5
    
    pos = np.where(predicted_results==1)[0]
    
    # 결과에서 Age와 Gender만 추출
    age = None
    gender = "Male"  # 기본값은 Male
    
    for label in label_col[pos]:
        if label.startswith("Age-"):
            age = label.split("-")[1]  # Age- 뒤의 값만 추출 (예: Adult)
        elif label == "Gender-Female":
            gender = "Female"
    
    return {"age": age, "gender": gender}

# ─── CONFIG ───────────────────────────────────────────────────────────────────
cv2.setLogLevel(1)
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"
MODEL_PATH = "../weights/person_face_yolo11m.pt"
ATT_MODEL_PATH = "../weights/Resnet50_best_model.pth"
RTSP_URL   = "rtsp://admin:admin%233333@172.30.1.102:554/Streaming/Channels/102"

# Colors (BGR)
PERSON_COLOR = (60,179,113)
FACE_COLOR   = (0,215,255)
AREA1_COLOR  = (45, 85,135)
AREA2_COLOR  = (135,45, 85)

# Normalized ROIs
ROI1 = (0.05, 0.05, 0.45, 0.85)
ROI2 = (0.55, 0.05, 0.95, 0.85)

Area_A1_Polygon = np.array([
    [0, 2150],
    [0, 1650],
    [1500, 1425],
    [3475, 2150]
], dtype=np.int32)

Area_A2_Polygon = np.array([
    [3675, 2150],
    [1600, 1175],
    [2900, 950],
    [3825, 1275]
], dtype=np.int32)

polygon_height = 200

Top_Polygon_Area_A1 = Area_A1_Polygon.copy()
Top_Polygon_Area_A1[:, 1] -= polygon_height
Top_Polygon_Area_A2 = Area_A2_Polygon.copy()
Top_Polygon_Area_A2[:, 1] -= polygon_height

# Drawing constants
FONT     = cv2.FONT_HERSHEY_SIMPLEX
FSCALE   = 0.6
FTHICK   = 2
LINE_AA  = cv2.LINE_AA

# Define the label_col
label_col = np.array(['Age-Young', 'Age-Adult', 'Age-Old', 'Gender-Female',
   'Hair-Length-Short', 'Hair-Length-Long', 'Hair-Length-Bald',
   'UpperBody-Length-Short', 'UpperBody-Color-Black',
   'UpperBody-Color-Blue', 'UpperBody-Color-Brown',
   'UpperBody-Color-Green', 'UpperBody-Color-Grey',
   'UpperBody-Color-Orange', 'UpperBody-Color-Pink',
   'UpperBody-Color-Purple', 'UpperBody-Color-Red',
   'UpperBody-Color-White', 'UpperBody-Color-Yellow',
   'UpperBody-Color-Other', 'LowerBody-Length-Short',
   'LowerBody-Color-Black', 'LowerBody-Color-Blue',
   'LowerBody-Color-Brown', 'LowerBody-Color-Green',
   'LowerBody-Color-Grey', 'LowerBody-Color-Orange',
   'LowerBody-Color-Pink', 'LowerBody-Color-Purple', 'LowerBody-Color-Red',
   'LowerBody-Color-White', 'LowerBody-Color-Yellow',
   'LowerBody-Color-Other', 'LowerBody-Type-Trousers&Shorts',
   'LowerBody-Type-Skirt&Dress', 'Accessory-Backpack', 'Accessory-Bag',
   'Accessory-Glasses-Normal', 'Accessory-Glasses-Sun', 'Accessory-Hat'])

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

def format_duration_ms(seconds):
    minutes = int(seconds // 60)
    sec = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{minutes:02}:{sec:02}.{millis:03}"

def draw_3d_box(frame, x1, y1, x2, y2, depth=20, color=(0, 255, 0), thickness=2):
    
    base = np.array([
        [x1, y1],
        [x2, y1],
        [x2, y2],
        [x1, y2]
    ], dtype=np.int32)

    
    top = base.copy()
    top[:, 0] -= depth  
    top[:, 1] -= depth  

    # 면 연결선
    for i in range(4):
        pt1 = tuple(base[i])
        pt2 = tuple(top[i])
        cv2.line(frame, pt1, pt2, color, thickness, LINE_AA)

    
    cv2.polylines(frame, [base], True, color, thickness, LINE_AA)
    cv2.polylines(frame, [top], True, color, thickness, LINE_AA)

    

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

    person_crop = frame[y1:y2, x1:x2]
    att_model = torch.load(ATT_MODEL_PATH)
    inference_result = perform_inference(att_model, person_crop)
    print(f"Person {disp_id} - Age: {inference_result['age']}, Gender: {inference_result['gender']}")

    # change to 3d style
    draw_3d_box(frame, x1, y1, x2, y2, depth=20, color=color, thickness=t)

    # compute label (times)
    rec = times[disp_id]
    # elapsed (if currently in area, add now-entry)
    now = time.time()
    a1 = rec['area1_acc'] + (now - rec['area1_entry'] if rec['area1_entry'] else 0)
    a2 = rec['area2_acc'] + (now - rec['area2_entry'] if rec['area2_entry'] else 0)
    label = f"P{disp_id}  A1:{format_duration_ms(a1)}s  A2:{format_duration_ms(a2)}s"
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
        in1 = is_inside_polygon(Area_A1_Polygon, cx, cy)
        in2 = is_inside_polygon(Area_A2_Polygon, cx, cy)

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
        cv2.line(frame, pt1, pt2, (255, 0, 0), 2)
    return frame

# ─── QT GUI ────────────────────────────────────────────────────────────────────
class MainWindow(QMainWindow):
    def __init__(self, src):
        super().__init__()
        self.stream = YOLO(MODEL_PATH).track(
            source=src, classes=[0,1], imgsz=640,
            conf=0.5, device="cuda", persist=True, stream=True, verbose = False,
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

        # draw 3D Polygon
        faces_Area_A1 = get_faces(Area_A1_Polygon, Top_Polygon_Area_A1)
        faces_Area_A2 = get_faces(Area_A2_Polygon, Top_Polygon_Area_A2)
        frame = draw_transparent_faces(frame, faces_Area_A1, color=(255, 0, 255), alpha=0.1)
        frame = draw_transparent_faces(frame, faces_Area_A2, color=(0, 255, 255), alpha=0.1)
        frame = draw_outline(frame, Area_A1_Polygon, Top_Polygon_Area_A1)
        frame = draw_outline(frame, Area_A2_Polygon, Top_Polygon_Area_A2)
        # draw 3D Polygon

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
