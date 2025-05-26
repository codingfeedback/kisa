import numpy as np

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tracker.OC_SORT.trackers.ocsort_tracker.ocsort import OCSort

class OCSORTTracker:
    def __init__(self, det_thresh=0.2):
        self.tracker = OCSort(det_thresh, max_age=60, min_hits=3, 
        iou_threshold=0.3, delta_t=3, asso_func="ciou", inertia=0.4, use_byte=True)

    def update(self, detections, img_info=None, img_size=None):
        """
        detections: (N, 5) numpy array [x1, y1, x2, y2, score]
        classes: (N,) numpy array (int)
        img_info: (height, width)
        img_size: (height, width)
        """
        # img_info와 img_size가 없으면 예외 처리 또는 기본값 설정
        if img_info is None or img_size is None:
            raise ValueError("img_info와 img_size를 반드시 전달해야 합니다.")

        tracks = self.tracker.update(detections, img_info, img_size)
        results = []
        for trk in tracks:
            x1, y1, x2, y2, track_id = trk
            cls = 0  # 단일 클래스라면 0, 여러 클래스면 매칭 필요
            confidence = detections[0][4]
            # print(f"confidence : {confidence}")
            results.append({
                "bbox": [float(x1), float(y1), float(x2), float(y2)],
                "track_id": int(track_id),
                "class": int(cls),
                "confidence" : round(float(confidence),2)
            })
        return results