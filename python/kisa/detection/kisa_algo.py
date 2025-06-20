from collections import defaultdict
import time, cv2, numpy as np
from utils.utils import calculate_intersection_ratio, determine_bbox_movement_with_crossing, except_situation_func

LOITER_THRESHOLD = 10.0 # 10초 이상 체류 → 배회

class KISA_ALGO:
    def __init__(self, alert_cb, areas, area_types, parent_start_time):
        # self.start_time = time.time()
        self.start_time = parent_start_time
        self.id_map = {} # raw → disp
        self.next_disp = 1
        self.hist = defaultdict(list) # disp → [(x,y,t)]
        self.times = {} # disp → dict
        self.alert_cb = alert_cb # 콜백(영역명, disp_id)
        self.alert = alert_cb # MainWindow._alert
        self.areas = areas # np.ndarray([[x,y]...])
        self.area_types = area_types
        self.last_boxes = []
        self.loitering_active = False
        self.prev_bboxes = {}  # 사람 ID별 이전 프레임 bbox 저장용
        self.except_flag = False
        self.state = defaultdict(lambda: {
            "inside": False,
            "enter_t": None,
            "is_line_cross_from_outside": False,
            "intrusion_sent": False,
            "loiter_sent": False,
            "except_cnt": 0,
        })


    # --------------------------------------------------------
    def update(self, tracker_res, frame_idx, fps):
        now = frame_idx / fps # 동영상 기준 시간(초)
        # now = time.time() - self.start_time

        self.last_boxes = tracker_res

        for area, area_type in zip(self.areas, self.area_types):
            for b in tracker_res or [None]:
                if b is None:
                    continue
                x1, y1, x2, y2 = map(int, b['bbox'])
                pid = int(b['track_id'])
                bbox_polygon = [x1, y1, x2, y2]

                S = self.state[pid]
                is_area_approach = 0.95 <= calculate_intersection_ratio(bbox_polygon, area) <= 1.0

                if area_type == "Loitering":
                    bbox_curr = bbox_polygon

                    bbox_prev = self.prev_bboxes.get(pid)
                    flag = None
                    if bbox_prev is not None:

                        flag = determine_bbox_movement_with_crossing(area, bbox_prev, bbox_curr)
                        if flag == 'enter':
                            S["is_line_cross_from_outside"] = True
                            self.except_flag = True

                    self.prev_bboxes[pid] = bbox_curr

                    if S["is_line_cross_from_outside"] and is_area_approach:
                        if not S["inside"]:
                            print(f"[{now:.1f}s] ID {pid} entered loitering area.")
                            S["inside"] = True
                            S["enter_t"] = now

                    if not self.except_flag and not S["is_line_cross_from_outside"] and is_area_approach:
                        if bbox_prev is not None:  
                            S["except_cnt"] += 1

                            if S["except_cnt"] == 30:

                                S["enter_t"] = now
                                self.alert("LOITERING", pid, now + 11)
                                S["loiter_sent"] = True
                                self.except_flag = True
                
                elif area_type == "Intrusion":
                    bbox_curr = bbox_polygon

                    bbox_prev = self.prev_bboxes.get(pid)

                    flag = None
                    if bbox_prev is not None:
                        flag = determine_bbox_movement_with_crossing(area, bbox_prev, bbox_curr)
                        if flag == 'enter':
                            print(f"[{now:.1f}s] ID {pid} entered intrusion area.")
                            S["is_line_cross_from_outside"] = True
                            

                    self.prev_bboxes[pid] = bbox_curr
                    # print(f"area => {self.area}, bbox => {bbox_polygon}, {calculate_intersection_ratio(bbox_polygon, self.area)}")
                    if S["is_line_cross_from_outside"] and is_area_approach:
                        if not S["inside"]:
                            S["inside"] = True
                            S["enter_t"] = now
                            self.alert("INTRUSION", pid, now + 1)
                            S["intrusion_sent"] = True
                            self.except_flag = True

                    if not self.except_flag and not S["is_line_cross_from_outside"] and is_area_approach:
                        if bbox_prev is not None:  
                            S["except_cnt"] += 1
                            if S["except_cnt"] == 30:
                                S["enter_t"] = now
                                self.alert("INTRUSION", pid, now + 1)
                                S["intrusion_sent"] = True
                                self.except_flag = True

            if area_type == "Loitering":
                inside_pids = [pid for pid, state in self.state.items() if state.get("inside", False)]
                if inside_pids:

                    latest_pid = max(inside_pids, key=lambda pid: self.state[pid]["enter_t"])

                    latest_state = self.state[latest_pid]
                    dwell = now - latest_state["enter_t"]

                    if not latest_state.get("loiter_sent", False) and dwell >= LOITER_THRESHOLD:
                        self.alert("LOITERING", latest_pid, now + 1)
                        latest_state["loiter_sent"] = True