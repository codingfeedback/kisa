# import numpy as np

# from pathlib import Path
# import sys
# import os
# sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# from tracker.OC_SORT.trackers.deepsort_tracker.deepsort import DeepSort

# if getattr(sys, 'frozen', False):
#     # onefile 모드로 묶였을 때 압축 해제된 경로
#     BASE_DIR = Path(sys._MEIPASS)
# else:
#     # 평상시 스크립트 위치 기준
#     BASE_DIR = Path(__file__).resolve().parent.parent

# REID_MODEL_PATH = (BASE_DIR / "weights" / "osnet_x0_75_msmt17.pth").as_posix()

# class DEEPSORTTracker:
#     def __init__(self):
#         self.tracker = DeepSort(model_path=REID_MODEL_PATH, max_dist=0.1, min_confidence=0.3, nms_max_overlap=1.0, 
#                                 max_iou_distance=0.7, max_age=30, n_init=3, nn_budget=100, use_cuda=True)

#     def update(self, detections, img_info=None, img_size=None, ori_img=None):
#         """
#         detections: (N, 5) numpy array [x1, y1, x2, y2, score]
#         classes: (N,) numpy array (int)
#         img_info: (height, width)
#         img_size: (height, width)
#         """
#         # img_info와 img_size가 없으면 예외 처리 또는 기본값 설정
#         if img_info is None or img_size is None:
#             raise ValueError("img_info와 img_size를 반드시 전달해야 합니다.")

#         tracks = self.tracker.update(detections, img_info, img_size, ori_img)
#         results = []
#         for trk in tracks:
#             x1, y1, x2, y2, track_id = trk
#             cls = 0  # 단일 클래스라면 0, 여러 클래스면 매칭 필요
#             results.append({
#                 "bbox": [float(x1), float(y1), float(x2), float(y2)],
#                 "track_id": int(track_id),
#                 "class": int(cls)
#             })
#         return results