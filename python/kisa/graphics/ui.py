# ui.py ── PySide6 영상 + UI
import cv2, sys, time, os, numpy as np
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui  import QImage, QPixmap, QGuiApplication, QKeyEvent, QPainter, QColor, QFont, QTextCursor
from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit
from utils.utils import (draw_area_prisms, format_ms, PERSON_CLR, PERSON_IN_A1,
                   FACE_CLR, FONT, FSCALE, FTHICK, LINE_AA, TRACK_COLORS, Area_A1, Area_A2)
from detection.tracker import ZoneTracker
from detection.detection import YOLODetector

class MainWindow(QMainWindow):
    def __init__(self, src, device="cuda"):
        super().__init__()
        self.det = YOLODetector(src, device)
        self.trk = ZoneTracker(self._alert, Area_A2)
        self._build_ui()
        self._timer = QTimer(self); self._timer.timeout.connect(self._next); self._timer.start(30)
        self.warning_text = ""
        self.warning_start = 0
        self.warning_duration = 5  # seconds
        self.start_time = time.time()   # wall-clock start
        self.frame_count = 0            # running frame counter
        self.last_fps_update = 0        # throttle UI refresh (optional)
        self.fps_refresh = 0.5          # seconds between FPS text updates
        self.frame_w = None
        self.frame_h = None
        self.paused = False
        self.src_name = os.path.basename(src) if os.path.isfile(src) else src

    # ── Alarm callback ──
    def _alert(self, area, pid):
        # plain msg
        msg_plain = f"[ALERT] {area}: P{pid} entered!"

        cur_frame = self.frame_count
        elapsed   = time.time() - self.start_time
        hh, mm = divmod(int(elapsed), 3600)
        mm, ss = divmod(mm, 60)
        ts_str = f"{hh:02}:{mm:02}:{ss:02}"          # 00:03:17 format

        # log msg
        full_msg = f"[{ts_str} | F{cur_frame:,}] {msg_plain}"

        # console + OSD
        print(full_msg)
        self.warning_text  = "WARNING: " + msg_plain
        self.warning_start = time.time()

        # insert log msg on the top
        cursor = self.log.textCursor()
        cursor.movePosition(QTextCursor.Start)
        cursor.insertHtml(f"<span style='color:white'>{full_msg}</span><br>")
        
    # ── UI Setup ──
    def _build_ui(self):
        # ── Create video display area ──
        self.video = QLabel(alignment=Qt.AlignCenter)
        self.video.setStyleSheet("background:#2C3E50;")
        self.video.setMinimumSize(640, 360)
        
        # ── log area ──
        self.info = QTextEdit()                 # ← QTextEdit, not QLabel
        self.info.setReadOnly(True)
        self.info.setFixedHeight(200)
        self.info.setStyleSheet("background:#fff;color:#000; padding:8px;font-size:16px;")
        
        # ── Log area ──
        self.log  = QTextEdit(readOnly=True)
        self.log.setStyleSheet("background:#000;color:#fff;"
                               "padding:6px;font-size:16px;")
        
        # ── Right box (Info up, Log down) ────
        rightbox = QVBoxLayout()
        rightbox.setContentsMargins(0, 0, 0, 0)
        rightbox.addWidget(self.info)          
        rightbox.addWidget(self.log, 1)        
        
        right = QWidget(); right.setLayout(rightbox)
        right.setFixedWidth(380)               
        
        # ── Horizontal layout ──
        hbox = QHBoxLayout()
        hbox.setContentsMargins(0, 0, 0, 0)
        hbox.addWidget(self.video, stretch=3)  # Left side
        hbox.addWidget(right, stretch=1)   # Right side

        # ── Set layout to central widget ──
        container = QWidget()
        container.setLayout(hbox)
        self.setCentralWidget(container)

        # ── Set window size ──
        scr=QGuiApplication.primaryScreen().availableGeometry()
        self.resize(scr.width(), int(scr.height()*0.9))
        self.setWindowTitle("AI-Cam Zone Monitor")

    # ── Frame Loop ──
    def _next(self):
        try:
            res=next(self.det)
        except StopIteration:
            self._timer.stop(); return

        frame=res.orig_img
        if self.frame_w is None:      # 첫 프레임에서만
            self.frame_h, self.frame_w = frame.shape[:2]
        if self.paused:
            pass  # 아무 계산도 안 함
        else:
            self.trk.update(res)
        
        # ── 영역 다각형 시각화  ──────────────────────────
        cv2.polylines(
            frame,
            [Area_A2.astype(int)],   # 꼭 int32로 캐스팅
            isClosed=True,
            color=(0, 255, 0),       # 연두색
            thickness=5,
            lineType=cv2.LINE_AA
        )

        # ── Draw warning OSD if active ──
        if self.warning_text and (time.time() - self.warning_start < self.warning_duration):
            cv2.putText(frame, self.warning_text, (50, 100), FONT, 2.0, (0, 0, 255), 4, LINE_AA)
            if (not self.paused) and (time.time() - self.warning_start > self.warning_duration):
                self.warning_text = ""
        else:
            self.warning_text = ""  # Clear if time's up
        
        # ── 사람/얼굴 그리기 ──
        for b in res.boxes:
            if b.id is None: continue
            if int(b.cls)==0: self._draw_person(frame,b)
            else: self._draw_face(frame,b)

        rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
        h,w,_=rgb.shape
        qimg=QImage(rgb.data,w,h,3*w,QImage.Format_RGB888)
        
        # ── update counters ───────────────────────────────────────────
        self.frame_count += 1
        elapsed = time.time() - self.start_time
        fps = self.frame_count / elapsed if elapsed else 0

        if time.time() - self.last_fps_update > self.fps_refresh:
            stats_html = (
                # 큰 제목·기본 30px
                "<span style='font-size:18px; color:black'>"
                f"<b>&nbsp;• Name: {self.src_name}<br>"   
                f"<b>&nbsp;• Width: {self.frame_w}px<br>"
                f"<b>&nbsp;• Height: {self.frame_h}px<br>"
                f"<b>&nbsp;• Frames:</b> {self.frame_count:,}<br>"
                f"<b>&nbsp;• Elapsed:</b> {elapsed:0.1f}&nbsp;s<br>"
                f"<b>&nbsp;• FPS:</b> {fps:0.1f}<br>"
                "</span>"
            )
            self.info.setHtml(stats_html)           # overwrite stats pane
            self.last_fps_update = time.time()
        
        self.video.setPixmap(QPixmap.fromImage(qimg).scaled(
            self.video.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))

        
    def _draw_person(self, f, box):
        pid = int(box.id)

        # --- id_map 방어 ---
        if pid not in self.trk.id_map:
            self.trk.id_map[pid] = len(self.trk.id_map) + 1
        disp_id = self.trk.id_map[pid]

        x1,y1,x2,y2 = map(int, box.xyxy.cpu().numpy()[0])
        cx, cy = (x1 + x2) // 2, y2

        in_area = cv2.pointPolygonTest(Area_A2, (cx, cy), False) >= 0
        clr     = PERSON_IN_A1 if in_area else PERSON_CLR
        
        # ── 3-D 사다리꼴 바운딩 박스 ────────────────
        depth = 40
        base  = np.array([[x1,y1],[x2,y1],[x2,y2],[x1,y2]])
        top   = base.copy(); top[:,0] -= depth; top[:,1] -= depth
        for p, t in zip(base, top):
            cv2.line(f, tuple(p), tuple(t), clr, 2, LINE_AA)
        cv2.polylines(f, [base], True, clr, 2, LINE_AA)
        cv2.polylines(f, [top],  True, clr, 2, LINE_AA)
        
        # ── 체류 시간 텍스트(원하면 유지) ─────────────
        if disp_id in self.trk.times:
            rec = self.trk.times[disp_id]
            now = time.time()
            a1  = rec["a1_acc"]+(now-rec["a1_ent"] if rec["a1_ent"] else 0)
            a2  = rec["a2_acc"]+(now-rec["a2_ent"] if rec["a2_ent"] else 0)
            lbl = f"P{disp_id}\nA1:{format_ms(a1)}s\nA2:{format_ms(a2)}s"
            self._boxed_text(f, lbl, (x1, y1), (x2, y2), clr)
        else:
            # 체류시간 관리 로직을 안 쓰면 간단 라벨만
            cv2.putText(f, f"P{disp_id}", (x1, y1-10),
                        FONT, 0.8, clr, 2, LINE_AA)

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

    # ── keyPressEvent redefinition ----------------------------------------
    def keyPressEvent(self, e: QKeyEvent):
        key = e.key()

        # Quit
        if key in (Qt.Key_Escape, Qt.Key_Q):
            self.close()
            return

        # Pause shortcut key  (S 키)
        if key == Qt.Key_S and not self.paused:
            self.paused = True
            self.warning_text = "⏸  PAUSED  (press 'W' to resume)"
            
            pix = self.video.pixmap().copy()
            painter = QPainter(pix)
            painter.setRenderHint(QPainter.TextAntialiasing)
            painter.setPen(QColor(255,   0,   0))           # 빨간 글씨
            painter.setFont(QFont("Arial", 24, QFont.Bold)) # 크기·굵기
            painter.drawText(50, 100, self.warning_text)    # 위치 (x,y)
            painter.end()

            self.video.setPixmap(pix)
            self._timer.stop()
            return

        # Play shortcut key  (W 키)
        if key == Qt.Key_W and self.paused:
            self._timer.start()
            self.warning_text = ""          # PAUSED 문구 제거
            self.paused = False
            return