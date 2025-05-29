import cv2, sys, time, os, numpy as np
import xml.etree.ElementTree as ET
from PySide6.QtGui  import QImage, QPixmap, QGuiApplication, QKeyEvent, QPainter, QColor, QFont, QTextCursor, QPen, QBrush
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QLineEdit, QDialog, QDialogButtonBox,
                               QHBoxLayout, QLabel, QTextEdit, QPushButton, QFileDialog, QMessageBox)
from utils.utils import ( format_ms, PERSON_CLR, PERSON_IN_A1,
                   FACE_CLR, FONT, FSCALE, FTHICK, LINE_AA, parse_map_file)
from utils.sa_writer import save_sa_xml
from detection.multizone import MultiZoneManager
from controller.editor import Editor    
from graphics.config import VIDEO_DIR, MAP_DIR, VERSION
from detection.detection import YOLODetector


def get_last_dir(self, kind):
    path = self.settings_paths[kind]
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            last_dir = f.read().strip()
            if os.path.isdir(last_dir):
                return last_dir
    return ""

def save_last_dir(self, file_path, kind):
    last_dir = os.path.dirname(file_path)
    path = self.settings_paths[kind]
    with open(path, "w", encoding="utf-8") as f:
        f.write(last_dir)

# 📂 버튼
def open_video(self):
    last_dir = get_last_dir(self, VIDEO_DIR)
    file, _ = QFileDialog.getOpenFileName(
        self, "비디오 선택", last_dir, "Videos (*.mp4 *.avi *.mkv *.mov)")
    if file:
        save_last_dir(self, file, VIDEO_DIR)
        load_video(self, file)
        
def open_rtsp(self):
    dlg = QDialog(self)
    dlg.setWindowTitle("RTSP 주소 입력")

    label = QLabel("RTSP 주소를 입력하세요:")
    line_edit = QLineEdit()
    line_edit.setMinimumWidth(400)  

    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)

    layout = QVBoxLayout()
    layout.addWidget(label)
    layout.addWidget(line_edit)
    layout.addWidget(buttons)
    dlg.setLayout(layout)

    if dlg.exec():
        url = line_edit.text()
        if url:
            self.video_src = url
            load_video(self, url)
            

def next_rtsp_idx(self):
    if self.current_rtsp_idx is None:
        return
    self.current_rtsp_idx += 1
    if self.current_rtsp_idx >= len(self.rtsp_files):
        self.current_rtsp_idx = 0
    return self.current_rtsp_idx



def open_rtsp_list(self):
    last_dir = get_last_dir(self, VIDEO_DIR)
    file_path, _ = QFileDialog.getOpenFileName(
        self, "RTSP 리스트(XML) 열기", last_dir, "XML 파일 (*.xml)"
    )
    if not file_path:
        return
    save_last_dir(self, file_path, VIDEO_DIR)
    self.xml_path = file_path
    tree = ET.parse(self.xml_path)
    root = tree.getroot()

    base_elem = root.find('./Paths/Path')
    base_path = base_elem.text.strip() if base_elem is not None and base_elem.text else ""

    self.rtsp_files = [
        os.path.join(base_path, fn.text.strip())
        for fn in root.findall('./Clips/Video/Clip/FileName')
        if fn.text and fn.text.strip()
    ]
    self.rtsp_map_files = [
        os.path.join(
            get_last_dir(self, MAP_DIR),
            os.path.splitext(os.path.basename(rtsp))[0].rsplit('_', 1)[0] + ".map"
        )
        for rtsp in self.rtsp_files
    ]
    print(f"RTSP LIST: {self.rtsp_files}")
    print(f"RTSP MAP LIST: {self.rtsp_map_files}")

    self.current_rtsp_idx = 0
        


def set_video_list(self, video_files):
    """동영상 목록 설정"""
    self.video_list = video_files
    self.current_video_idx = 0
    if self.video_list:
        load_video(self, self.video_list[0])

def load_video(self, video_path: str):
    
    self.frame_count=0
    self.start_time = time.time()
    self.video_src = video_path
    # VLC HTTP 스트리밍일 경우 사전 확인

    # 이벤트 초기화
    self.events = []

    # 실제 영상 분석 시작
    if len(self.rtsp_map_files) > 0 and self.current_rtsp_idx < len(self.rtsp_map_files):
        self.zone_manager = MultiZoneManager(video_path, self.device, self._alert, self.start_time, self.rtsp_map_files[self.current_rtsp_idx])
    else:
        self.zone_manager = MultiZoneManager(video_path, self.device, self._alert, self.start_time)
    
    next_rtsp_idx(self)

    if self.zone_manager.frame_width and self.zone_manager.frame_height:
        self.frame_w = int(self.zone_manager.frame_width)
        self.frame_h = int(self.zone_manager.frame_height)
    self.src_name = os.path.basename(video_path) if not video_path.startswith("http") else video_path
    self._timer.start()
    
    
def save_events(self):
    if not hasattr(self, "video_src"):
        QMessageBox.warning(self, "경고", "먼저 비디오를 열어 주세요.")
        return
    """SA 파일 저장"""
    print(f"SA 생성 시작... self.video_src={self.video_src}, self.events={self.events}")

    sa_events = []
    event_map = {}  # pid → (start_time, class_name)
    
    if not self.events:
        print("⚠ 이벤트 없음 → SA 강제 생성")
        sa_events.append({
                "class": "NONE",
                "start_time_sec": 0,
                "duration_sec": 0
            })      

    for event in self.events:
        pid = event["pid"]
        etype = event["event_type"]

        if etype in ["INTRUSION", "LOITERING"]:
            cls_name = "Intrusion" if etype == "INTRUSION" else "Loitering"
            event_map[pid] = (event["time"], cls_name)

        elif etype in ["LOITERING_EXIT", "INTRUSION_EXIT"] and pid in event_map:
            start_time, cls_name = event_map.pop(pid)
            duration = event["time"] - start_time
            sa_events.append({
                "class": cls_name,
                "start_time_sec": start_time,
                "duration_sec": duration
            })

    # 종료 이벤트가 없는 pid도 강제 기록
    if event_map:
        print(f"[⚠] 종료 이벤트가 없는 PID 강제 기록: {list(event_map.keys())}")
    for pid, (start_time, cls_name) in event_map.items():
        sa_events.append({
            "class": cls_name,
            "start_time_sec": start_time,
            "duration_sec": 0
        })
    
    
    
    ####### Save results modified by config.py
    output_dir = f"output/SA/{VERSION}"
    os.makedirs(output_dir, exist_ok=True)
    
    xml_fname = f"{self.src_name}_sa.xml"
    try:
        xml_fname = os.path.basename(self.rtsp_files[self.current_rtsp_idx]).replace(".mp4", "_sa.xml")
    except Exception as e:
        print(f"Error: {e}")
        xml_fname = f"{self.src_name}_sa.xml"
        
    sa_path = os.path.join(output_dir, xml_fname)
    print(f"######## SA EVNETS={sa_events}")
    save_sa_xml(self.video_src, sa_events, sa_path)
    print(f"✔ SA 생성 완료: {sa_path}")
    
def init_times(self):
    self._timer.stop()
    save_events(self)
    
    load_video(self, self.video_src)
    

def open_map_file(self):
    
    last_dir = get_last_dir(self, MAP_DIR)
    file, _ = QFileDialog.getOpenFileName(self, "영역정보 파일 열기", last_dir, "Map Files (*.map *.xml)")
    if not file:
        return

    save_last_dir(self, file, MAP_DIR)

    areas, area_types = parse_map_file(file)
    if not areas:
        QMessageBox.warning(self, "오류", f"영역 정보를 읽을 수 없습니다:\n{file}")
        return

    self.zone_manager.set_areas(areas, area_types, self._alert)

    if self.frame_w and self.frame_h and len(areas) > 0:
        self.edit_idx = 0
        self.editor = Editor(
            frame_size=(self.frame_w, self.frame_h),
            label_rect=self.video_label.geometry(),
            points=areas[0].tolist()
        )
    
    self.loaded_map_name = os.path.basename(file)
    
    msg = f"{os.path.basename(file)}에서 {len(areas)}개 영역 로드됨\n\n" + \
        "\n".join(f"{i+1}. {typ}" for i, typ in enumerate(area_types))
    QMessageBox.information(self, "맵 파일 로드 완료", msg)
    
    
def change_model_file(self):
    file, _ = QFileDialog.getOpenFileName(
        self, "YOLO 모델 파일 선택", "./weights", "YOLO 모델 (*.pt *.onnx *.pth)"
    )
    if file:
        if hasattr(self, "zone_manager") and self.zone_manager:
            if hasattr(self.zone_manager, "detector"):
                self.zone_manager.detector.load_model(file)
            else:
                self.zone_manager.detector = YOLODetector(model_path=file)
        else:
            self.det = YOLODetector(model_path=file)
    