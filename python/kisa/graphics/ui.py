# ui.py ── PySide6 영상 + UI
import cv2, sys, time, os, numpy as np
import xml.etree.ElementTree as ET
from PySide6.QtCore import QTimer, Qt, QPoint
from PySide6.QtGui  import QImage, QPixmap, QGuiApplication, QKeyEvent, QPainter, QColor, QFont, QTextCursor, QPen, QBrush, QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QLineEdit, QDialog, QDialogButtonBox, QInputDialog,
                               QHBoxLayout, QLabel, QTextEdit, QPushButton, QFileDialog, QMessageBox)
from utils.utils import ( format_ms, PERSON_CLR, PERSON_IN_A1,
                   FACE_CLR, FONT, FSCALE, FTHICK, LINE_AA, parse_map_file)
from graphics.draw_utils import draw_person, boxed_text, draw_face, activate_draw_area, prompt_and_activate_draw_area, draw_polygon_points
from graphics.key_func import keyPressEvent, mousePressEvent
from graphics.video_utils import  open_video, open_rtsp, open_rtsp_list, save_events, init_times, open_map_file, save_map_file, play_next_rtsp, open_source, save_events_v2
from config import VIDEO_DIR, MAP_DIR, VERSION
from detection.video_processor import VideoProcessor
from base_algo.all_area_algo import AllAreaAlgo

os.environ['OPENCV_FFMPEG_CAPTURE_OPTIONS'] = 'rtsp_transport;tcp'

class MainWindow(QMainWindow):
    def __init__(self, src, device="cuda"):
        super().__init__()
        self.device = device
        self.events = []  # 이벤트 저장
        self.video_src = src
        self.rtsp_files = []
        self.rtsp_map_files = []
        self.current_rtsp_idx = None
        self.current_display_frame = None
        self.is_rtsp = False  # RTSP 여부
        self.cap = None
        self.fps = 25 # 기본 FPS

        # ts로 안정적으로 넘기기 0725
        self.last_ts = -1
        self.video_end_threshold = 1000


        # 동영상 폴더 목록 관련
        self.video_list = []
        self.video_list_idx = 0

        # ----------------------------------
        self.frame_w = None
        self.frame_h = None
        self.paused = False
        self.warning_text = ""
        self.warning_start = 0
        self.warning_duration = 5  # 경고 메시지 유지 시간 (초)
        self.frame_idx = 0
        self.fps_refresh = 1.0
        self.start_time = time.time()
        self.last_fps_update = time.time()
        self.src_name = os.path.basename(src) if src else ""
        # ----------------------------------

        self.drawing_area = False
        self.drawn_points = []
        self.current_area_tag = None

        self._build_ui()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._next_frame)

        self.video_processor = VideoProcessor(device=device, alert_cb=self._alert, parent_start_time=self.start_time)

        self.settings_paths = {
                VIDEO_DIR: os.path.expanduser("~/.aicam_last_video_dir.txt"),
                MAP_DIR:   os.path.expanduser("~/.aicam_last_map_dir.txt")
            }


     # ───────────── UI ─────────────
    def _build_ui(self):
        self.video_label = QLabel(alignment=Qt.AlignCenter)
        self.video_label.setStyleSheet("background:#2C3E50;")
        self.video_label.setMinimumSize(640, 360)
        self.video_label.mousePressEvent = lambda event: mousePressEvent(self, event)

        # ── log area ──
        self.info = QTextEdit(readOnly=True)
        self.info.setFixedHeight(200)
        self.info.setStyleSheet("background:#fff;color:#000; padding:8px;font-size:16px;")

        # ── Log area ──
        self.log  = QTextEdit(readOnly=True)
        self.log.setStyleSheet("background:#000;color:#fff;"
                               "padding:6px;font-size:16px;")

        # ── btn area ──
        btn_rtsp_list   = QPushButton("📋 RTSP LIST")
        btn_rtsp   = QPushButton("📡 RTSP 열기")
        btn_open   = QPushButton("🎞️ 비디오 열기")
        btn_map    = QPushButton("📁 영역정보 열기")
        btn_draw_area = QPushButton("🖱️ 영역 지정")
        btn_save_map = QPushButton("💾 영역정보 저장")
        btn_export = QPushButton("⤴ SA 내보내기")
        btn_initial = QPushButton("🔄 초기화")

        btn_rtsp_list.clicked.connect(lambda: [open_rtsp_list(self), self.video_label.setFocus()])
        btn_rtsp.clicked.connect(lambda: [open_rtsp(self), self.video_label.setFocus()])
        btn_open.clicked.connect(lambda: [open_video(self), self.video_label.setFocus()])
        btn_map.clicked.connect(lambda: [open_map_file(self), self.video_label.setFocus()])
        btn_draw_area.clicked.connect(lambda: [prompt_and_activate_draw_area(self), self.video_label.setFocus()])
        btn_save_map.clicked.connect(lambda: [save_map_file(self), self.video_label.setFocus()])
        btn_export.clicked.connect(lambda: [save_events_v2(self, AllAreaAlgo.event_list), self.video_label.setFocus()])
        btn_initial.clicked.connect(lambda: [init_times(self), self.video_label.setFocus()])

        # ── Right box (Info up, Log down) ────
        rightbox = QVBoxLayout()
        rightbox.addWidget(btn_rtsp_list)
        rightbox.addWidget(btn_rtsp)
        rightbox.addWidget(btn_open)
        rightbox.addWidget(btn_map)
        rightbox.addWidget(btn_draw_area)
        rightbox.addWidget(btn_save_map)
        rightbox.addWidget(btn_export)
        rightbox.addWidget(btn_initial)
        rightbox.addWidget(self.info)
        rightbox.addWidget(self.log, 1)

        right = QWidget(); right.setLayout(rightbox)
        right.setFixedWidth(380)

        # ── Horizontal layout ──
        hbox = QHBoxLayout()
        hbox.addWidget(self.video_label, stretch=3)  # Left side
        hbox.addWidget(right, stretch=1)   # Right side

        # ── Set layout to central widget ──
        container = QWidget()
        container.setLayout(hbox)
        self.setCentralWidget(container)

        # ── Set window size ──
        scr=QGuiApplication.primaryScreen().availableGeometry()
        self.resize(scr.width(), int(scr.height()*0.9))
        self.setWindowTitle("AI-Cam Zone Monitor")
        self.move(0, 0)



    # ── Alarm callback ──
    def _alert(self, event_type, person_id, timestamp):
        print(f"🔥 [ALERT LOG] 호출됨: {event_type}, ID={person_id}, timestamp={timestamp:.2f}")
        """이벤트 발생 시 호출"""
        self.events = [ev for ev in self.events if ev["event_type"] != event_type]

        self.events.append({
            "event_type": event_type,
            "pid": person_id,
            "time": timestamp
        })

        if self.current_display_frame is not None:
            # 저장할 파일명 생성
            if self.is_rtsp:
                video_file_name = os.path.basename(self.rtsp_files[self.current_rtsp_idx]).replace(".mp4", "")
            else:
                video_file_name = os.path.splitext(self.src_name)[0]
            print(f"???????????????????? {video_file_name}")
            filename = f"alert_{event_type}_{video_file_name}.jpg"

            root_dir = "alert_frame_save"
            # 저장 디렉토리 생성
            os.makedirs(root_dir, exist_ok=True)

            # 이미지 저장
            save_path = os.path.join(root_dir, filename)
            cv2.imwrite(save_path, self.current_display_frame)

            print(f"[ALERT FRAME SAVED] {save_path}")
            self.log.append(f"📸 Alert frame saved: {filename}")


        self.log.append(f"[{time.strftime('%H:%M:%S')}] {event_type} - ID: {person_id}")

        msg_plain = f"[ALERT] {event_type}: P{person_id} entered!"

        cur_frame = self.frame_idx
        hh, mm = divmod(int(timestamp), 3600)
        mm, ss = divmod(mm, 60)
        ts_str = f"{hh:02}:{mm:02}:{ss:02}"  # ex) 00:03:17 format

        # 로그 메시지
        msg_plain = f"[ALERT] {event_type}: P{person_id} entered!"
        cur_frame = self.frame_idx

        # 동영상 시간 기준으로 로그 남기기
        full_msg = f"[{ts_str} | F{cur_frame:,}] {msg_plain}"

        # console + OSD
        print(full_msg)
        self.warning_text  = "WARNING: " + msg_plain
        self.warning_start = time.time()

        # insert log msg on the top
        cursor = self.log.textCursor()
        cursor.movePosition(QTextCursor.Start)
        cursor.insertHtml(f"<span style='color:white'>{full_msg}</span><br>")

        print(f"[ALERT] {event_type} triggered for ID {person_id} at {timestamp:.2f}s")



   # ───────────────────────── Frame Loop ─────────────────────────
    def _next_frame(self):

        frame, done, video_ts  = self.get_next_frame()

        # RTSP or Video file
        if done:
            time.sleep(2)
            
            # 알고리즘 이벤트 리스트 저장 후 초기화
            save_events(self, AllAreaAlgo.event_list)
            AllAreaAlgo.event_list.clear()
            ###

            print("[INFO] No more frames to process or video ended.")
            if self.rtsp_files and hasattr(self, "base_rtsp_url"):
                if self.current_rtsp_idx >= len(self.rtsp_files) - 1:
                    print("INFO ALL RTSP have been processed. Exiting application")
                    self._timer.stop()
                    QApplication.instance().quit()
                    return 
                else:
                    play_next_rtsp(self)
            else:
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            return
        else:
            pass

        # Run Video Process
        if not self.video_processor:
            return
        self.video_processor.process(frame, frame_idx=self.frame_idx, fps=self.fps,current_time_sec=video_ts)

        self.frame_h, self.frame_w = frame.shape[:2]

        # ROI, BBOX Area Visualization
        if self.video_processor.areas:
            frame = self.video_processor.draw_rois(frame)

        if self.video_processor.zone_area:
            for b in self.video_processor.zone_area.last_boxes:
                draw_person(self.video_processor, frame, b)

        # Warning OSD
        if self.warning_text and time.time() - self.warning_start < self.warning_duration:
            cv2.putText(frame, self.warning_text, (50, 100),
                        FONT, 2.0, (0, 0, 255), 4, LINE_AA)

        # Copy Frame completed Drawing for SA
        self.current_display_frame = frame.copy()


        # -------- If Draw mode: Display ROI points  --------
        if (getattr(self, "drawing_area", False) and self.drawn_points) or (len(self.drawn_points) == 4):
            draw_polygon_points(self, frame, self.drawn_points)
        # ---------------------------------------------------


        # ──---------------- Display Video ──----------------
        rgb  = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        qimg = QImage(rgb.data, rgb.shape[1], rgb.shape[0],
                      3*rgb.shape[1], QImage.Format_RGB888)
        self.video_label.setPixmap(QPixmap.fromImage(qimg).scaled(
            self.video_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        # ──------------------------------──-----------------

        # -------------- Video information  -----------------
        map_info = ""
        if hasattr(self, "loaded_map_name"):
            map_info = f"<b>• Map File:</b> {self.loaded_map_name}"

        if time.time() - self.last_fps_update > self.fps_refresh:
            self.info.setHtml(
                f"<span style='font-size:16px'>"
                f"<b>• Name:</b> {self.src_name}<br>"
                f"<b>• Size:</b> {self.frame_w}×{self.frame_h}<br>"
                f"<b>• Frames:</b> {self.frame_idx:,}<br>"
                f"<b>• Time:</b> {video_ts:0.2f}<br>"
                f"<b>{map_info}</span>"  # map 파일 이름만 출력
                f"<br>"
                f"<span style='font-size:12px'>"
                f"<b>· shortcuts:</b><br>"
                f"<b> - 'A' | 'D' : 100frame Move</b><br>"
                f"<b> - 'S' | 'F' : 1frame Move  </b><br>"
                f"<b> - 'Space': Play/Pause, 'Q': Quit</b>"
                )
        # ---------------------------------------------------



    def get_next_frame(self):
        """
        Returns:
            frame (np.ndarray): 영상 프레임, 실패 시 None
            done (bool): 끝/에러 여부 (True면 종료)
            current_time_sec (float): 현재 프레임의 영상상 시간 (초)
        """
        if (not hasattr(self, "video_processor") or
            not hasattr(self.video_processor, "detector") or
            self.video_processor.detector is None):
            print("[WARNING] Detector is not initialized.")
            return None, True, 0
        
        if self.cap is None or not self.cap.isOpened():
            print("[WARNING] cap is already released or not opened")
            return None, True, 0
        
        ret, frame = self.cap.read()
        self.frame_idx = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES))

        if not ret or frame is None:
            print(f"[Frame {getattr(self, 'frame_idx', -1)}] No more frames to process.")
            return None, True, 0

        ts = self.cap.get(cv2.CAP_PROP_POS_MSEC)

        # if self.last_ts > 0 and ts < self.last_ts - self.video_end_threshold:
        #     print(f"[Frame {self.frame_idx}] Timestamp reset detected: {self.last_ts:.2f} -> {ts:.2f}")
        #     return None, True, 0
        # elif ts <= 0 and self.last_ts > 0:
        #     print(f"[Frame {self.frame_idx}] Timestamp reset to zero: {self.last_ts:.2f} -> {ts:.2f}")
        #     return None, True, 0
        
        # if ret and ts > 0:
        #     self.last_ts = ts

        current_time_sec = ts / 1000.0


        return frame, False, current_time_sec


    def keyPressEvent(self, event):
        try:
            keyPressEvent(self, event)
            self.video_label.setFocus()
        except Exception as e:
            print(f"[WARNING] keyPressEvent failed: {e}")


    def closeEvent(self, event):
        if self.cap and self.cap.isOpened():
            self.cap.release()
        if hasattr(self, "_timer") and self._timer.isActive():
            self._timer.stop()
        cv2.destroyAllWindows()
        super().closeEvent(event)