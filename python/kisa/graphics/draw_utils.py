#draw_utils.py
import cv2, sys, time, os, numpy as np
import xml.etree.ElementTree as ET
from PySide6.QtCore import Qt
from utils.utils import ( format_ms, PERSON_CLR, PERSON_IN_A1,
                   FACE_CLR, FONT, FSCALE, FTHICK, LINE_AA, parse_map_file)
from PySide6.QtWidgets import QMessageBox, QInputDialog

from graphics.key_func import keyPressEvent, mousePressEvent

def reset_draw_state(self):
    """Draw 관련 상태 일괄 초기화 (모든 화면/모드 공통 사용)"""
    self.drawing_area = False
    self.drawn_points = []
    self.current_area_tag = None
    self.video_label.setCursor(Qt.ArrowCursor)
    self.warning_text = ""
    


def draw_polygon_points(self, frame, points):
    """화면에 다각형 점+선 표시 통합 함수"""
    if not points:
        return
    pts = np.array(points, dtype=np.int32)
    for pt in points:
        cv2.circle(frame, pt, 2, (0,0,255), -1)
    if len(points) == 4:
        cv2.polylines(frame, [pts], isClosed=True, color=(0,0,255), thickness=2)
    elif len(points) > 1:
        cv2.polylines(frame, [pts], isClosed=False, color=(0,0,255), thickness=2)


def boxed_text(FONT, FSCALE, FTHICK, LINE_AA, f, text, tl, br, clr):
    lines = text.split("\n")
    pad = 4
    sizes = [cv2.getTextSize(l, FONT, FSCALE, FTHICK)[0] for l in lines]
    w = max(s[0] for s in sizes)
    h_line = sizes[0][1]
    total_h = len(lines) * h_line + int(h_line * 0.2) * (len(lines) - 1)
    x1, y1 = tl
    x2, y2 = br
    ty = y1 - total_h - 2 * pad if y1 - total_h - 2 * pad > 0 else y2 + pad
    cv2.rectangle(f, (x1, ty - pad), (x1 + w + 2 * pad, ty + total_h + pad), clr, -1, LINE_AA)
    for i, l in enumerate(lines):
        y = ty + i * (h_line + int(h_line * 0.2)) + h_line
        cv2.putText(f, l, (x1 + pad, y), FONT, FSCALE, (0, 0, 0), FTHICK + 1, LINE_AA)


def draw_person(self, f, box):
        if box["track_id"] is None:
            return
        pid = int(box["track_id"])
        box_confidence = float(box["confidence"])

        # --- 메인 트래커가 없으면 종료 ---
        main_trk = self.tracks[0] if self.tracks else None
        if not main_trk:
            # print("if not main_trk:")
            return
        # height, width = f.shape[:2]

        # # box["bbox"]를 NumPy 배열로 변환
        # bbox_np = np.array(box["bbox"])

        # # bbox_np가 1차원 배열이라면 2차원 배열로 변환
        # if bbox_np.ndim == 1:
        #     bbox_np = bbox_np.reshape(1, -1)  # (1, 4) 형태로 변환

        # # 좌표 조정
        # bbox_np[0, 0] += (width - 640)  # x1 좌표 조정
        # bbox_np[0, 2] += (width - 640)  # x2 좌표 조정

        # # 다시 리스트로 변환
        # box["bbox"] = bbox_np.flatten().tolist()

        x1, y1, x2, y2 = map(int, (box["bbox"]))
        cx, cy = (x1 + x2) // 2, y2
        
        in_area = (
        hasattr(main_trk, "area") and
        main_trk.area is not None and
        main_trk.area.shape[0] >= 3 and
        cv2.pointPolygonTest(main_trk.area, (cx, cy), False) >= 0
        )
        clr     = PERSON_IN_A1 if in_area else PERSON_CLR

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



def draw_face(f, b):
    x1, y1, x2, y2 = map(int, b.xyxy.cpu().numpy()[0])
    cv2.rectangle(f, (x1, y1), (x2, y2), FACE_CLR, 2, LINE_AA)
    

def activate_draw_area(self, area_tag):
    print("[Notice]Activating draw area mode for tag:", area_tag)
    self.drawing_area = True
    self.drawn_points = []
    self.current_area_tag = area_tag
    self.warning_text = f"Drawing '{area_tag}' area: click points, ENTER/ESC=finish"
    self.video_label.setCursor(Qt.CrossCursor)
    self.video_label.setMouseTracking(True)
    # Draw 시작 시 재생 일시정지
    self._timer.stop()
    self.video_label.mousePressEvent = lambda event: mousePressEvent(self, event)
    if hasattr(self, "log"):
        self.log.append(f"🖱️ Now drawing '{area_tag}'.")
    self._next_frame()  # Draw 모드 진입시 한 번 새로 그림
    

def prompt_and_activate_draw_area(self):
    if not hasattr(self, 'loaded_map_path') or not self.loaded_map_path:
        QMessageBox.warning(self, "경고", "먼저 맵 파일을 열어주세요.")
        return
    area_types = ["Loitering","Intrusion"]
    area_tag, ok = QInputDialog.getItem(self, "영역 종류 선택", "영역 태그를 선택하세요:", area_types, 0, False)
    if ok and area_tag:
        activate_draw_area(self, area_tag)