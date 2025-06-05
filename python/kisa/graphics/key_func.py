#key_func.py
import cv2, sys, time, os, numpy as np
import xml.etree.ElementTree as ET
from PySide6.QtCore import Qt
from PySide6.QtGui  import  QKeyEvent
from controller.editor import Editor  


# ── keyPressEvent redefinition ────────────────────────────
def keyPressEvent(self, e: QKeyEvent):
    key = e.key()
    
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

    # 'S'키: 1프레임 이전으로 이동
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
    
    # 'F'키: 1프레임 이후로 이동    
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
    
    if key == Qt.Key_L:      # 'L' key
        self.activate_draw_area("Loitering")
        return
    if key == Qt.Key_I:      # 'I' key
        self.activate_draw_area("Intrusion")
        return
    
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