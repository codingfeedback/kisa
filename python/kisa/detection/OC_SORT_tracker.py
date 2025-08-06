import numpy as np
import cv2

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tracker.OC_SORT.trackers.ocsort_tracker.ocsort import OCSort

class OCSORTTracker:
    def __init__(self, det_thresh=0.1):
        self.tracker = OCSort(det_thresh, max_age=60, min_hits=3, 
        iou_threshold=0.3, delta_t=3, asso_func="ciou", inertia=0.2, use_byte=True)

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
        for i, trk in enumerate(tracks):
            x1, y1, x2, y2, track_id = trk
            # print(f"Track {track_id} displayed at frame {self.tracker.frame_count}")
            cls = 0  # 단일 클래스라면 0, 여러 클래스면 매칭 필요
            confidence = detections[i][4]  # detections에서 confidence 값 가져오기

            results.append({
                "bbox": [float(x1), float(y1), float(x2), float(y2)],
                "track_id": int(track_id),
                "class": int(cls),
                "confidence": round(float(confidence), 3)  # confidence 값 추가
            })
        return results