#key_func.py
import cv2, sys, time, os, numpy as np
import xml.etree.ElementTree as ET
from PySide6.QtCore import Qt
from PySide6.QtGui  import  QKeyEvent
from PySide6.QtWidgets import QApplication


# ── keyPressEvent redefinition ────────────────────────────
def keyPressEvent(self, e: QKeyEvent):
    if not self or not hasattr(self, "isVisible") or not self.isVisible():
        return  # 창이 이미 닫혔으면 무시
    key = e.key()

    # Quit
    if key in (Qt.Key_Escape, Qt.Key_Q):
        cv2.destroyAllWindows()
        self.close()
        return

    # 스페이스 키: 재생/정지 토글
    if key == Qt.Key_Space:
        toggle_pause(self)
        return

    # --- 프레임 점프 기능 추가 ---
    jump_frames = int(self.fps * 5) if hasattr(self, 'fps') else 100

    # 'A'키: 5초 이전으로 이동
    if key == Qt.Key_A and self.cap:
        cur_frame = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES))
        new_frame = max(0, cur_frame - jump_frames)
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, new_frame)
        self.frame_count = new_frame
        self._next_frame()
        return

    # 'D'키: 5초 이후로 이동
    if key == Qt.Key_D and self.cap:
        total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        cur_frame = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES))
        new_frame = min(total_frames - 1, cur_frame + jump_frames)
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, new_frame)
        self.frame_count = new_frame
        self._next_frame()
        return

    # 'S'키: 1프레임 이전으로 이동
    if key == Qt.Key_S and self.cap:
        cur_frame = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES))
        new_frame = max(0, cur_frame - 2)
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, new_frame)
        self.frame_count = new_frame
        self._next_frame()
        return

    # 'F'키: 1프레임 이후로 이동
    if key == Qt.Key_F and self.cap:
        total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        cur_frame = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES))
        new_frame = min(total_frames - 1, cur_frame + 1)
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, new_frame)
        self.frame_count = new_frame
        self._next_frame()
        return

    # 영역 그리기 기능 시작
    if key == Qt.Key_L:      # 'L' key
        self.activate_draw_area("Loitering")
        return
    if key == Qt.Key_I:      # 'I' key
        self.activate_draw_area("Intrusion")
        return

    # 영역 그리기 종료
    if self.drawing_area and key in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Escape):
        self.drawing_area = False
        self.video_label.setCursor(Qt.ArrowCursor)
        self.warning_text = ""
        print(f"<{self.current_area_tag}>")
        for x, y in self.drawn_points:
            print(f"\t<Point>{x},{y}</Point>")
        print(f"</{self.current_area_tag}>")
        if hasattr(self, "log"):
            self.log.append(f"<b>XML Output:</b>\n<{self.current_area_tag}>")
            for x, y in self.drawn_points:
                self.log.append(f"<Point>{x},{y}</Point>")
            self.log.append(f"</{self.current_area_tag}>\n")
        self.drawn_points = []
        return


def mousePressEvent(self, event):
    # 점 추가 (왼쪽 클릭)
    if self.drawing_area and event.button() == Qt.LeftButton:
        pos = event.pos()
        x = int(pos.x() * self.frame_w / self.video_label.width())
        y = int(pos.y() * self.frame_h / self.video_label.height())
        if len(self.drawn_points) < 4:
            self.drawn_points.append((x, y))
            if hasattr(self, "log"):
                self.log.append(f"Point: {x},{y}")
            self._next_frame()
        if len(self.drawn_points) == 4:
            self.drawing_area = False
            self.video_label.setCursor(Qt.ArrowCursor)
            self.warning_text = ""
            if hasattr(self, "log"):
                self.log.append("✅ 4 points selected. Drawing complete.")
            self._timer.start()   # Draw 끝났으니 타이머 재시작!
        return

    # 점 취소 (오른쪽 클릭)
    if self.drawing_area and event.button() == Qt.RightButton:
        if self.drawn_points:
            undone = self.drawn_points.pop()  # 마지막 점 삭제
            if hasattr(self, "log"):
                self.log.append(f"↩️ Undo Point: {undone}")
            self._next_frame()  # 즉시 화면 갱신
        return


def toggle_pause(self):
    self.paused = not self.paused
    if self.paused:
        self._timer.stop()
        self.warning_text = "PAUSED  (press SPACE to resume)"
    else:
        self._timer.start()
        self.warning_text = ""
