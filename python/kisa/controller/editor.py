# controller/editor.py
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Tuple, Optional

import numpy as np
from PySide6.QtCore import QPoint, QRect

@dataclass
class Editor:
    """편집 포인트와 좌표 변환을 캡슐화하는 클래스."""
    frame_size: Tuple[int, int]          # 원본 프레임 (w, h)
    label_rect: QRect                    # self.video.geometry()
    points: List[List[int]] = field(default_factory=list)

    # ── 좌표 변환 : QLabel → 원본 프레임 ──────────────────
    def label_to_frame(self, lp: QPoint) -> Optional[QPoint]:
        fw, fh = self.frame_size
        lw, lh = self.label_rect.width(), self.label_rect.height()
        if fw == 0 or lh == 0:
            return None

        lr, fr = lw / lh, fw / fh
        if fr > lr:                                      # 위·아래 여백
            s   = fw / lw
            ypd = (lh - fh / s) / 2
            if not ypd <= lp.y() <= lh - ypd:
                return None
            return QPoint(int(lp.x() * s), int((lp.y() - ypd) * s))
        else:                                            # 좌·우 여백
            s   = fh / lh
            xpd = (lw - fw / s) / 2
            if not xpd <= lp.x() <= lw - xpd:
                return None
            return QPoint(int((lp.x() - xpd) * s), int(lp.y() * s))

    # ── 편집 동작 ────────────────────────────────────────
    def add(self, p: QPoint) -> None:
        self.points.append([p.x(), p.y()])
        self._sort_ccw()

    def delete(self, p: QPoint, thresh: int = 40) -> None:
        if not self.points:
            return
        px, py = p.x(), p.y()
        idx, d2 = min(
            enumerate((px - x) ** 2 + (py - y) ** 2 for x, y in self.points),
            key=lambda t: t[1],
        )
        if d2 < thresh ** 2:
            del self.points[idx]

    # ── 내부 : 반시계 정렬 ────────────────────────────────
    def _sort_ccw(self) -> None:
        if not self.points:
            return
        cx = sum(x for x, _ in self.points) / len(self.points)
        cy = sum(y for _, y in self.points) / len(self.points)
        self.points.sort(key=lambda p: np.arctan2(p[1] - cy, p[0] - cx))

    # ── cv2.polylines용 N×2 배열 ────────────────────────
    @property
    def np_array(self) -> np.ndarray:
        return np.array(self.points, dtype=np.int32)
