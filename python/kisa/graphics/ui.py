# ui.py ── PySide6 영상 + UI
import cv2, sys, time
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui  import QImage, QPixmap, QGuiApplication, QKeyEvent
from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel
from utils.utils import (draw_area_prisms, format_ms, PERSON_CLR, PERSON_IN_A1,
                   FACE_CLR, FONT, FSCALE, FTHICK, LINE_AA, TRACK_COLORS, Area_A1, Area_A2)
from detection.tracker import ZoneTracker
from detection.detection import YOLODetector
import numpy as np

class MainWindow(QMainWindow):
    def __init__(self, src, device="cuda"):
        super().__init__()
        self.det = YOLODetector(src, device)
        self.trk = ZoneTracker(self._alert)
        self._build_ui()
        self._timer = QTimer(self); self._timer.timeout.connect(self._next); self._timer.start(30)

    # ── 알림 콜백 ──
    def _alert(self, area, pid):
        print(f"[ALERT] {area}: P{pid} entered!")

    # ── UI 셋업 ──
    def _build_ui(self):
        self.video = QLabel(alignment=Qt.AlignCenter)
        self.video.setStyleSheet("background:#2C3E50;")
        lay=QVBoxLayout(); lay.setContentsMargins(0,0,0,0); lay.addWidget(self.video)
        w=QWidget(); w.setLayout(lay); self.setCentralWidget(w)

        scr=QGuiApplication.primaryScreen().availableGeometry()
        self.resize(scr.width(), int(scr.height()*0.9))
        self.setWindowTitle("AI-Cam Zone Monitor")

    # ── 프레임 루프 ──
    def _next(self):
        try:
            res=next(self.det)
        except StopIteration:
            self._timer.stop(); return

        frame=res.orig_img
        self.trk.update(res)

        # ── 영역 · 통계 그리기 ──
        frame=draw_area_prisms(frame)
        self._draw_stats(frame, frame.shape[1])

        # ── 사람/얼굴 그리기 ──
        for b in res.boxes:
            if b.id is None: continue
            if int(b.cls)==0: self._draw_person(frame,b)
            else: self._draw_face(frame,b)

        rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
        h,w,_=rgb.shape
        qimg=QImage(rgb.data,w,h,3*w,QImage.Format_RGB888)
        self.video.setPixmap(QPixmap.fromImage(qimg).scaled(
            self.video.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))

    # ── 개별 사람 ──
    def _draw_person(self, f, box):
        disp_id=self.trk.id_map[int(box.id)]
        x1,y1,x2,y2=map(int,box.xyxy.cpu().numpy()[0])
        # in1=cv2.pointPolygonTest(tuple(self.trk.id_map), (x1, y2), False)>=0
        
        cx = (x1 + x2) // 2
        cy = y2
        in1 = cv2.pointPolygonTest(Area_A1, (cx, cy), False) >= 0
    
    
        clr=PERSON_IN_A1 if in1 else PERSON_CLR
        depth=40
        base=np.array([[x1,y1],[x2,y1],[x2,y2],[x1,y2]])
        top=base.copy(); top[:,0]-=depth; top[:,1]-=depth
        for p,t in zip(base,top): cv2.line(f,tuple(p),tuple(t),clr,2,LINE_AA)
        cv2.polylines(f,[base],True,clr,2,LINE_AA)
        cv2.polylines(f,[top],True,clr,2,LINE_AA)

        rec=self.trk.times[disp_id]; now=time.time()
        a1=rec["a1_acc"]+(now-rec["a1_ent"] if rec["a1_ent"] else 0)
        a2=rec["a2_acc"]+(now-rec["a2_ent"] if rec["a2_ent"] else 0)
        lbl=f"P{disp_id}\nA1:{format_ms(a1)}s\nA2:{format_ms(a2)}s"
        self._boxed_text(f,lbl,(x1,y1),(x2,y2),clr)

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

    # ── 영역 통계 헤더 ──
    def _draw_stats(self,f,fw):
        alpha=0.3; h=90
        roi=f[0:h,:,:].astype("float32"); roi*=1-alpha; f[0:h,:,:]=roi.astype("uint8")
        off=30; half=fw//2
        def txt(area,name,x,c):
            cv2.putText(f,f"{name} [IN/OUT/NOW] : [{area['in']:02}/{area['out']:02}/{len(area['now']):02}]",
                        (x,60),FONT,2,c,3)
        txt(self.trk.area1,"Area1",off,(102,0,255))
        txt(self.trk.area2,"Area2",half+off,(0,255,215))

    # ── 종료 키 ──
    def keyPressEvent(self,e:QKeyEvent):
        if e.key() in (Qt.Key_Escape,Qt.Key_Q): self.close()