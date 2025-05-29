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
