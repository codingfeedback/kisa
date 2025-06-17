import numpy as np
import cv2

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tracker.Deep_OC_SORT.trackers.ocsort_embedding.ocsort import OCSort

class OCSORTTracker:
    def __init__(self, det_thresh=0.25):
        self.tracker = OCSort(det_thresh, max_age=60, min_hits=2, 
        iou_threshold=0.3, delta_t=3, asso_func="ciou", inertia=0.4, use_byte=True, cmc_off=True)

    def update(self, detections, img_info=None, img_size=None, frame=None):
        """
        detections: (N, 5) numpy array [x1, y1, x2, y2, score]
        img_info: (height, width) tuple
        img_size: (height, width) tuple  
        frame: numpy array (H, W, C) 실제 이미지 데이터
        """
        if not hasattr(self, '_frame_count'):
            self._frame_count = 0
        self._frame_count += 1
        
        # 객체 수를 포함한 고유 태그
        tag = f"frame_{self._frame_count}_objs_{len(detections)}"
        if img_info is None or img_size is None:
            raise ValueError("img_info와 img_size를 반드시 전달해야 합니다.")

        # Deep OC-SORT에 필요한 img_tensor와 img_numpy 생성
        if frame is None:
            # frame이 없으면 더미 데이터 생성
            h, w = img_size
            img_numpy = np.zeros((h, w, 3), dtype=np.uint8)
            img_tensor = np.zeros((1, 3, h, w), dtype=np.float32)
        else:
            # 실제 프레임에서 이미지 데이터 추출
            img_numpy = frame  # OpenCV 이미지 (H, W, C)
            # tensor 형태로 변환 (B, C, H, W)
            img_tensor = np.transpose(frame, (2, 0, 1))[np.newaxis, ...].astype(np.float32)

        # print(f"Current frame_count : {self.tracker.frame_count}")
    
        tracks = self.tracker.update(detections, img_tensor, img_numpy, tag)
        results = []
        for trk in tracks:
            x1, y1, x2, y2, track_id = trk
            # print(f"Track {track_id} displayed at frame {self.tracker.frame_count}")
            cls = 0  # 단일 클래스라면 0
            
            # confidence 값 안전하게 가져오기
            if len(detections) > 0 and len(detections[0]) > 4:
                confidence = detections[0][4]
            else:
                confidence = 0.0

            results.append({
                "bbox": [float(x1), float(y1), float(x2), float(y2)],
                "track_id": int(track_id),
                "class": int(cls),
                "confidence": round(float(confidence), 3)
            })
        return results
