# ui.py ── PySide6 영상 + UI
import cv2, sys, time, os, numpy as np
import xml.etree.ElementTree as ET
from PySide6.QtCore import QTimer, Qt, QPoint
from PySide6.QtGui  import QImage, QPixmap, QGuiApplication, QKeyEvent, QPainter, QColor, QFont, QTextCursor, QPen, QBrush
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QLineEdit, QDialog, QDialogButtonBox,
                               QHBoxLayout, QLabel, QTextEdit, QPushButton, QFileDialog, QMessageBox)
from utils.utils import ( format_ms, PERSON_CLR, PERSON_IN_A1,
                   FACE_CLR, FONT, FSCALE, FTHICK, LINE_AA, parse_map_file)
from utils.sa_writer import save_sa_xml
from detection.multizone import MultiZoneManager
from controller.editor import Editor    

VIDEO_DIR = "video"
MAP_DIR   = "map"

# RTSP_MAP_DIR = "rtsp_map"


class MainWindow(QMainWindow):
    def __init__(self, src, device="cuda"):
        super().__init__()
        self.device = device
        self.det = None
        self.trk = None
        self.editor = None
        self.zone_manager = None
        self.events = []  # 이벤트 저장
        self._active   = {}
        self.video_src = src
        self.rtsp_files = []
        self.rtsp_map_files = []
        self.current_rtsp_idx = None
        self.edit_idx = 0
        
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
        self.frame_count = 0
        self.fps_refresh = 1.0
        self.start_time = time.time()
        self.last_fps_update = time.time()
        self.src_name = os.path.basename(src) if src else ""
        # ----------------------------------
        
        self._build_ui()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._next_frame)

        if src:
            self._load_video(src)
        
        self.settings_paths = {
                VIDEO_DIR: os.path.expanduser("~/.aicam_last_video_dir.txt"),
                MAP_DIR:   os.path.expanduser("~/.aicam_last_map_dir.txt")
            }
        
    def set_video_list(self, video_files):
        """동영상 목록 설정"""
        self.video_list = video_files
        self.current_video_idx = 0
        if self.video_list:
            self._load_video(self.video_list[0])

    def _load_video(self, video_path: str):
        print(f"video load {video_path}")
        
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
        
        self.next_rtsp_idx()

        if self.zone_manager.frame_width and self.zone_manager.frame_height:
            self.frame_w = int(self.zone_manager.frame_width)
            self.frame_h = int(self.zone_manager.frame_height)
        self.src_name = os.path.basename(video_path) if not video_path.startswith("http") else video_path
        self._timer.start()
        
    def _get_last_dir(self, kind):
        path = self.settings_paths[kind]
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                last_dir = f.read().strip()
                if os.path.isdir(last_dir):
                    return last_dir
        return ""

    def _save_last_dir(self, file_path, kind):
        last_dir = os.path.dirname(file_path)
        path = self.settings_paths[kind]
        with open(path, "w", encoding="utf-8") as f:
            f.write(last_dir)

    # 📂 버튼
    def _open_video(self):
        last_dir = self._get_last_dir(VIDEO_DIR)
        file, _ = QFileDialog.getOpenFileName(
            self, "비디오 선택", last_dir, "Videos (*.mp4 *.avi *.mkv *.mov)")
        if file:
            self._save_last_dir(file, VIDEO_DIR)
            self._load_video(file)
            
    def _open_rtsp(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("RTSP 주소 입력")

        label = QLabel("RTSP 주소를 입력하세요:")
        line_edit = QLineEdit()
        line_edit.setMinimumWidth(400)  # 👉 폭 확장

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
                self._load_video(url)
                
    def _open_rtsp_list(self):
        last_dir = self._get_last_dir(VIDEO_DIR)
        file_path, _ = QFileDialog.getOpenFileName(
            self, "RTSP 리스트(XML) 열기", last_dir, "XML 파일 (*.xml)"
        )
        if not file_path:
            return
        self._save_last_dir(file_path, VIDEO_DIR)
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
                self._get_last_dir(MAP_DIR),
                os.path.splitext(os.path.basename(rtsp))[0].rsplit('_', 1)[0] + ".map"
            )
            for rtsp in self.rtsp_files
        ]
        print(f"RTSP LIST: {self.rtsp_files}")
        print(f"RTSP MAP LIST: {self.rtsp_map_files}")

        self.current_rtsp_idx = 0
    def next_rtsp_idx(self):
        if self.current_rtsp_idx is None:
            return
        self.current_rtsp_idx += 1
        if self.current_rtsp_idx >= len(self.rtsp_files):
            self.current_rtsp_idx = 0
        return self.current_rtsp_idx
        
            

    def _open_map_file(self):
        # if not self.zone_manager:
        #     QMessageBox.warning(self, "경고", "먼저 비디오나 RTSP를 열어 주세요.")
        #     return
        
        last_dir = self._get_last_dir(MAP_DIR)
        file, _ = QFileDialog.getOpenFileName(self, "영역정보 파일 열기", last_dir, "Map Files (*.map *.xml)")
        if not file:
            return

        self._save_last_dir(file, MAP_DIR)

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
        
     # ───────────── UI ─────────────
    def _build_ui(self):
        self.video_label = QLabel(alignment=Qt.AlignCenter)
        self.video_label.setStyleSheet("background:#2C3E50;")
        self.video_label.setMinimumSize(640, 360)
        
        # ── log area ──
        self.info = QTextEdit(readOnly=True)                 # ← QTextEdit, not QLabel
        self.info.setFixedHeight(200)
        self.info.setStyleSheet("background:#fff;color:#000; padding:8px;font-size:16px;")
        
        # ── Log area ──
        self.log  = QTextEdit(readOnly=True)
        self.log.setStyleSheet("background:#000;color:#fff;"
                               "padding:6px;font-size:16px;")
        
        # ── btn area ──
        btn_open   = QPushButton("📂 비디오 열기")
        btn_rtsp   = QPushButton("📡 RTSP 열기")
        btn_rtsp_list   = QPushButton("📋 RTSP LIST")
        btn_map    = QPushButton("📁 영역정보 열기")
        btn_export = QPushButton("⤴ SA 내보내기")
        btn_initial = QPushButton("🔄 초기화")
        
        btn_open.clicked.connect(self._open_video)
        btn_rtsp.clicked.connect(self._open_rtsp)
        btn_rtsp_list.clicked.connect(self._open_rtsp_list)
        btn_map.clicked.connect(self._open_map_file)
        btn_export.clicked.connect(self._save_events)
        btn_initial.clicked.connect(self._init_times)

        
        
        # ── Right box (Info up, Log down) ────
        rightbox = QVBoxLayout()
        rightbox.addWidget(btn_open)
        rightbox.addWidget(btn_rtsp)
        rightbox.addWidget(btn_rtsp_list)
        rightbox.addWidget(btn_map)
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
    
        
    # ───────────────────────── 마우스 입력 ─────────────────────────
    # def mousePressEvent(self, ev):
    #     # print(f"Mouse Pressed: {ev.pos()}")
    #     if not self.editor or not self.video_label.geometry().contains(ev.pos()):
    #         return
    #     lp = ev.pos() - self.video_label.pos()
    #     fp = self.editor.label_to_frame(lp)
    #     if fp is None:
    #         return
    #     if ev.button() == Qt.LeftButton:
    #         self.editor.add(fp)
    #     elif ev.button() == Qt.RightButton:
    #         self.editor.delete(fp)
            
    #     # 선택된 트래커에만 반영
    #     if self.zone_manager and self.edit_idx < len(self.zone_manager.tracks):
    #         new_area = self.editor.np_array
    #         self.zone_manager.tracks[self.edit_idx].area = new_area
    #         self.zone_manager.areas[self.edit_idx] = new_area
    #     self._sync_area()

    def _sync_area(self):
        """Editor → Area(np) → Tracker 동기화, 그리고 화면 갱신"""
        if self.trk:
            self.trk.area = self.editor.np_array
        self.update()           # paintEvent 호출
        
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
        self.log.append(f"[{time.strftime('%H:%M:%S')}] {event_type} - ID: {person_id}")

        # plain msg
        msg_plain = f"[ALERT] {event_type}: P{person_id} entered!"

        cur_frame = self.frame_count
        elapsed   = time.time() - self.start_time
        hh, mm = divmod(int(timestamp), 3600)
        mm, ss = divmod(mm, 60)
        ts_str = f"{hh:02}:{mm:02}:{ss:02}"  # ex) 00:03:17 format

        # 로그 메시지
        msg_plain = f"[ALERT] {event_type}: P{person_id} entered!"
        cur_frame = self.frame_count

        # 동영상 시간 기준으로 로그 남기기
        full_msg = f"[{ts_str} | F{cur_frame:,}] {msg_plain}"

        # console + OSDㄴ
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
        # print("in _next_frame()")
        
        if not self.zone_manager:
            return
        
        # .. fame not using
        frame, done = self.zone_manager.update()
        
        if done:
            self._timer.stop()
            self._save_events()
            # 동영상 폴더 목록 관련
            # 다음 동영상으로 자동 전환
            if self.video_list:
                self.current_video_idx += 1
                if self.current_video_idx >= len(self.video_list):
                    self.current_video_idx = 0  # 목록 끝에 도달하면 처음으로
                self._load_video(self.video_list[self.current_video_idx])
            else:
                self._load_video(self.video_src)
            ##
            # self._load_video(self.video_src)
            # self.next_rtsp_idx()
            # return
        else :
            if self.trk and self.trk.area is not None and self.trk.area.shape[0] >= 2:
                cv2.polylines(frame, [self.trk.area.astype(int)], True,
                    (0, 255, 0), 5, cv2.LINE_AA)
        
        
        # 영역 시각화
        if self.zone_manager.areas:
            frame = self.zone_manager.draw_rois(frame)
        

        if self.frame_w is None:                          # ★ 첫 프레임
            self.frame_h, self.frame_w = frame.shape[:2]
            self.editor = Editor(
                frame_size=(self.frame_w, self.frame_h),
                label_rect=self.video_label.geometry(),
                points=self.zone_manager.areas[0].tolist() if self.zone_manager.areas else []
            )



        # 경고 OSD
        if self.warning_text and time.time() - self.warning_start < self.warning_duration:
            cv2.putText(frame, self.warning_text, (50, 100),
                        FONT, 2.0, (0, 0, 255), 4, LINE_AA)
            
        for trk in self.zone_manager.tracks:
            for b in trk.last_boxes:  # tracker 내부에서 저장했다면
                self._draw_person(frame, b)

        # QLabel update
        rgb  = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        qimg = QImage(rgb.data, rgb.shape[1], rgb.shape[0],
                      3*rgb.shape[1], QImage.Format_RGB888)
        self.video_label.setPixmap(QPixmap.fromImage(qimg).scaled(
            self.video_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        
        map_info = ""
        if hasattr(self, "loaded_map_name"):
            map_info = f"<b>• Map File:</b> {self.loaded_map_name}"

        # FPS·통계
        self.frame_count += 1
        elapsed = time.time() - self.start_time
        if time.time() - self.last_fps_update > self.fps_refresh:
            fps = self.frame_count / elapsed if elapsed else 0
            self.info.setHtml(
                f"<span style='font-size:16px'>"
                f"<b>• Name:</b> {self.src_name}<br>"
                f"<b>• Size:</b> {self.frame_w}×{self.frame_h}<br>"
                f"<b>• Frames:</b> {self.frame_count:,}<br>"
                # f"<b>• FPS:</b> {fps:0.1f}<br>"
                f"<b>• Time:</b> {elapsed:0.2f}<br>"
                f"<b>{map_info}</span>"  # map 파일 이름만 출력
                f"<br>"
                f"<span style='font-size:12px'>"
                f"<b>· shortcuts:</b><br>"
                f"<b> - '1'=DetectArea, '2'=Loitering, '3'=Intrusion</b><br>"
                f"<b> - 'Q': Quit</b>"
                ) 
            
            
    def _save_events(self):
        if not hasattr(self, "video_src"):
            QMessageBox.warning(self, "경고", "먼저 비디오를 열어 주세요.")
            return
        """SA 파일 저장"""
        print(f"SA 생성 시작... self.video_src={self.video_src}, self.events={self.events}")
        # 여기서 수정해야됨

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
        
        
        
        #######
        output_dir = "output"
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
    def _init_times(self):
        self._timer.stop()
        self._save_events()
        
        self._load_video(self.video_src)
        
        
    def _draw_person(self, f, box):
        if box["track_id"] is None:
            # print("if not hasattr(box, 'id') or box.id is None")
            return
        pid = int(box["track_id"])
        # print(f"draw pid : {pid}")
        box_confidence = float(box["confidence"])

        # --- 메인 트래커가 없으면 종료 ---
        main_trk = self.zone_manager.tracks[0] if self.zone_manager.tracks else None
        if not main_trk:
            # print("if not main_trk:")
            return

        # --- id_map 동기화 ---
        # if pid not in main_trk.id_map:
        #     main_trk.id_map[pid] = len(main_trk.id_map) + 1
        # disp_id = main_trk.id_map[pid]

        # --- 박스 위치 계산 ---
        # YOLO 형태
        # x1, y1, x2, y2 = map(int, box.xyxy.cpu().numpy()[0])
        # YOLO안씀
        x1, y1, x2, y2 = map(int, (box["bbox"]))
        cx, cy = (x1 + x2) // 2, y2
        
        in_area = (
        hasattr(main_trk, "area") and
        main_trk.area is not None and
        main_trk.area.shape[0] >= 3 and
        cv2.pointPolygonTest(main_trk.area, (cx, cy), False) >= 0
        )
        clr     = PERSON_IN_A1 if in_area else PERSON_CLR
        
        # ── 3-D 사다리꼴 바운딩 박스 ────────────────
        # depth = 5
        # base  = np.array([[x1,y1],[x2,y1],[x2,y2],[x1,y2]])
        # top   = base.copy(); top[:,0] -= depth; top[:,1] -= depth
        # for p, t in zip(base, top):
        #     cv2.line(f, tuple(p), tuple(t), clr, 2, LINE_AA)
        # cv2.polylines(f, [base], True, clr, 2, LINE_AA)
        # cv2.polylines(f, [top],  True, clr, 2, LINE_AA)

        # ── 일반 바운딩 박스 ────────────────
        cv2.rectangle(f, (x1, y1), (x2, y2), clr, 2)  

        
        # ── 체류 시간 텍스트(원하면 유지) ─────────────
        if hasattr(main_trk, "times") and pid in main_trk.times:
            rec = main_trk.times[pid]
            now = time.time()
            a1 = rec.get("a1_acc", 0.0) + (now - rec["a1_ent"] if rec.get("a1_ent") else 0)
            a2 = rec.get("a2_acc", 0.0) + (now - rec["a2_ent"] if rec.get("a2_ent") else 0)
            lbl = f"P{pid}\nA1:{format_ms(a1)}s\nA2:{format_ms(a2)}s"
            self._boxed_text(f, lbl, (x1, y1), (x2, y2), clr)
        else:
            cv2.putText(f, f"P{pid}", (x1, y1 - 10),
                        FONT, 0.8, clr, 2, LINE_AA)
            cv2.putText(f, f"{box_confidence}", (x1 + 35, y1 - 10),
                        FONT, 0.5, clr, 1, LINE_AA)

    def _boxed_text(self, f, text, tl, br, clr):
        lines=text.split("\n"); pad=4
        sizes=[cv2.getTextSize(l,FONT,FSCALE,FTHICK)[0] for l in lines]
        w=max(s[0] for s in sizes); h_line=sizes[0][1]
        total_h=len(lines)*h_line+int(h_line*0.2)*(len(lines)-1)
        x1,y1=tl; x2,y2=br
        ty=y1-total_h-2*pad if y1-total_h-2*pad>0 else y2+pad
        cv2.rectangle(f,(x1,ty-pad),(x1+w+2*pad,ty+total_h+pad),clr,-1,LINE_AA)
        for i,l in enumerate(lines):
            y=ty+i*(h_line+int(h_line*0.2))+h_line
            cv2.putText(f,l,(x1+pad,y),FONT,FSCALE,(0,0,0),FTHICK+1,LINE_AA)

    def _draw_face(self,f,b):
        x1,y1,x2,y2=map(int,b.xyxy.cpu().numpy()[0])
        cv2.rectangle(f,(x1,y1),(x2,y2),FACE_CLR,2,LINE_AA)
        

    # ── keyPressEvent redefinition ────────────────────────────
    def keyPressEvent(self, e: QKeyEvent):
        key = e.key()
        
        # Spacebar: Pause/Play toggle
        if key == Qt.Key_P:
            self.paused = not self.paused
            if self.paused:
                self._timer.stop()
                self.warning_text = "⏸  PAUSED  (press SPACE to resume)"
            else:
                self._timer.start()
                self.warning_text = ""
            return

        # Area choice (1, 2, 3)
        if key in (Qt.Key_1, Qt.Key_2, Qt.Key_3):
            self.edit_idx = key - Qt.Key_1
            if self.zone_manager and self.edit_idx < len(self.zone_manager.tracks):
                area = self.zone_manager.tracks[self.edit_idx].area
                self.editor = Editor(
                    frame_size=(self.frame_w, self.frame_h),
                    label_rect=self.video_label.geometry(),
                    points=area.tolist()
                )

        # Quit
        if key in (Qt.Key_Escape, Qt.Key_Q):
            self.close()
            return
        
        # --- 프레임 점프 기능 추가 ---
        # 100프레임 단위 점프
        jump_frames = 100
        jump_frame_1 = 1
        if hasattr(self.zone_manager, 'fps') and self.zone_manager.fps:
            jump_frames = int(self.zone_manager.fps * 5)

        # 'A'키: 100프레임 이전으로 이동
        if key == Qt.Key_A:
            if hasattr(self.zone_manager, 'cap') and self.zone_manager.cap:
                # 현재 프레임 위치
                cur_frame = int(self.zone_manager.cap.get(cv2.CAP_PROP_POS_FRAMES))
                new_frame = max(0, cur_frame - jump_frames)
                self.zone_manager.cap.set(cv2.CAP_PROP_POS_FRAMES, new_frame)
                self.frame_count = new_frame
                # self.start_time = time.time() - (new_frame / self.zone_manager.fps if hasattr(self.zone_manager, 'fps') else 0)
                # 다음 프레임 강제 갱신
                self._next_frame()
            return

        # 'D'키: 100프레임 이후로 이동
        if key == Qt.Key_D:
            if hasattr(self.zone_manager, 'cap') and self.zone_manager.cap:
                total_frames = int(self.zone_manager.cap.get(cv2.CAP_PROP_FRAME_COUNT))
                cur_frame = int(self.zone_manager.cap.get(cv2.CAP_PROP_POS_FRAMES))
                new_frame = min(total_frames - 1, cur_frame + jump_frames)
                self.zone_manager.cap.set(cv2.CAP_PROP_POS_FRAMES, new_frame)
                self.frame_count = new_frame
                # self.start_time = time.time() - (new_frame / self.zone_manager.fps if hasattr(self.zone_manager, 'fps') else 0)
                self._next_frame()
            return
        
        if key == Qt.Key_F:
            if hasattr(self.zone_manager, 'cap') and self.zone_manager.cap:
                total_frames = int(self.zone_manager.cap.get(cv2.CAP_PROP_FRAME_COUNT))
                cur_frame = int(self.zone_manager.cap.get(cv2.CAP_PROP_POS_FRAMES))
                new_frame = min(total_frames - 1, cur_frame)
                self.zone_manager.cap.set(cv2.CAP_PROP_POS_FRAMES, new_frame)
                self.frame_count = new_frame
                # self.start_time = time.time() - (new_frame / self.zone_manager.fps if hasattr(self.zone_manager, 'fps') else 0)
                self._next_frame()
            return
        
        if key == Qt.Key_S:
            if hasattr(self.zone_manager, 'cap') and self.zone_manager.cap:
                # 현재 프레임 위치
                cur_frame = int(self.zone_manager.cap.get(cv2.CAP_PROP_POS_FRAMES))
                new_frame = max(0, cur_frame - 2)
                self.zone_manager.cap.set(cv2.CAP_PROP_POS_FRAMES, new_frame)
                self.frame_count = new_frame
                # self.start_time = time.time() - (new_frame / self.zone_manager.fps if hasattr(self.zone_manager, 'fps') else 0)
                # 다음 프레임 강제 갱신
                self._next_frame()
            return

        # Pause shortcut key  (S 키)
        '''
        if key == Qt.Key_S and not self.paused:
            self.paused = True
            self.warning_text = "⏸  PAUSED  (press 'W' to resume)"
            
            pix = self.video_label.pixmap().copy()
            painter = QPainter(pix)
            painter.setRenderHint(QPainter.TextAntialiasing)
            painter.setPen(QColor(255,   0,   0))           # RED COLOR
            painter.setFont(QFont("Arial", 24, QFont.Bold)) # Size, Thickness
            painter.drawText(50, 100, self.warning_text)    # coordinate (x,y)
            painter.end()

            self.video_label.setPixmap(pix)
            self._timer.stop()
            return

        # Play shortcut key  (W 키)
        if key == Qt.Key_W and self.paused:
            self._timer.start()
            self.warning_text = ""          # PAUSED pharase clear
            self.paused = False
            return
        '''