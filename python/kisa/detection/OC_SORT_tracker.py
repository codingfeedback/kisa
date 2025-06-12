import numpy as np
import cv2

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tracker.OC_SORT.trackers.ocsort_tracker.ocsort_v2 import OCSort

class OCSORTTracker:
    def __init__(self, det_thresh=0.25):
        self.tracker = OCSort(det_thresh, max_age=60, min_hits=2, 
        iou_threshold=0.3, delta_t=3, asso_func="ciou", inertia=0.4, use_byte=True)
        
        self.state = {}  # 각 track_id의 상태를 저장할 딕셔너리
        self.ID_MATCH_DISTANCE = 50  # ID 매칭을 위한 최대 거리 (픽셀 단위)

    def _find_matching_pid(self, cx, cy):
        """가장 가까운 이전 ID 찾기"""
        min_distance = float('inf')
        best_match = None
        
        for pid, state in self.state.items():
            if state["last_cx"] is not None and state["last_cy"] is not None:
                distance = np.sqrt((cx - state["last_cx"])**2 + (cy - state["last_cy"])**2)
                if distance <= self.ID_MATCH_DISTANCE and distance < min_distance:
                    min_distance = distance
                    best_match = pid
        
        return best_match

    def update(self, detections, img_info=None, img_size=None):
        """
        detections: (N, 5) numpy array [x1, y1, x2, y2, score]
        classes: (N,) numpy array (int)
        img_info: (height, width)
        img_size: (height, width)
        """
        if img_info is None or img_size is None:
            raise ValueError("img_info와 img_size를 반드시 전달해야 합니다.")

        # print(f"Current frame_count : {self.tracker.frame_count}")

        tracks = self.tracker.update(detections, img_info, img_size)
        results = []
        for trk in tracks:
            x1, y1, x2, y2, track_id = trk
            # print(f"Track {track_id} displayed at frame {self.tracker.frame_count}")
            cls = 0  # 단일 클래스라면 0, 여러 클래스면 매칭 필요
            confidence = detections[0][4]  # detections에서 confidence 값 가져오기

            # 현재 bbox의 중심점 계산
            # cx = (x1 + x2) / 2
            # cy = (y1 + y2) / 2

            # # 이전 ID 매칭
            # matched_pid = self._find_matching_pid(cx, cy)
            # if matched_pid is not None:
            #     track_id = matched_pid  # 매칭된 ID로 업데이트

            # # 상태 업데이트
            # self.state[track_id] = {
            #     "last_cx": cx,
            #     "last_cy": cy
            # }

            results.append({
                "bbox": [float(x1), float(y1), float(x2), float(y2)],
                "track_id": int(track_id),
                "class": int(cls),
                "confidence": round(float(confidence), 3)  # confidence 값 추가
            })
        return results