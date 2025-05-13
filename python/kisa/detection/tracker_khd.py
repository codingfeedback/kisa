# tracker.py ── 영역 체류 시간 · IN/OUT 이벤트 관리

from collections import defaultdict
import time, cv2, numpy as np
from utils.utils import is_inside, calculate_intersection_ratio, determine_bbox_movement_with_crossing

MISSING_THRESH, ENTER_THRESH = 30, 6 # 프레임 단위

INTRUSION_GRACE = 2.0 # 이벤트 시작 후 2초 내 정상 검출
LOITER_THRESHOLD = 10.0 # 10초 이상 체류 → 배회
LOITER_GRACE = 10.0 # 이벤트 시작 후 10초 내 정상 검출

class ZoneTracker:
    def __init__(self, alert_cb, area_poly, area_type, parent_start_time):
        # self.start_time = time.time()
        self.start_time = parent_start_time
        self.id_map = {} # raw → disp
        self.next_disp = 1
        self.hist = defaultdict(list) # disp → [(x,y,t)]
        self.times = {} # disp → dict
        self.alert_cb = alert_cb # 콜백(영역명, disp_id)
        self.alert = alert_cb # MainWindow._alert
        self.area = area_poly # np.ndarray([[x,y]...])
        self.area_type = area_type
        self.last_boxes = []
        self.loitering_active = False
        self.prev_bboxes = {}  # 사람 ID별 이전 프레임 bbox 저장용
        self.state = defaultdict(lambda: {
            "inside": False,
            "enter_t": None,
            "is_line_cross_from_outside": False,
            "intrusion_sent": False,
            "loiter_sent": False,
            "loitering_approach" : False,
        })

    # --------------------------------------------------------
    def update(self, yolo_res, frame_idx, fps):
        # now = frame_idx / fps # 동영상 기준 시간(초)
        now = time.time() - self.start_time
        self.last_boxes = yolo_res

        # 1) 현재 프레임 사람(box)마다 처리
        for b in yolo_res:
            if int(b.cls) != 0 or b.id is None:
                continue
            pid = int(b.id)
            x1, y1, x2, y2 = map(int, b.xyxy.cpu().numpy()[0])
            bbox_polygon = [x1, y1, x2, y2]

            center_cx, center_cy = (x1 + x2) // 2, (y1 + y2) // 2
            
            if self.area_type == "Loitering" or self.area_type == "Intrusion":
                # IOU기반 사람 진입 판단
                # area&person 교차영역/ person 전체 박스
                is_area_approach = 0.8 <= calculate_intersection_ratio(bbox_polygon, self.area) <= 1

            # id switching 방지
            if pid not in self.id_map:
                self.id_map[pid] = self.next_disp
                self.next_disp += 1

            S = self.state[pid]
            
            
            # --- 배회(Loitering) 진입 | 이탈 ---
            # 라인 crossing 순간에만 True
            # Loitering 영역 처리
            # .map파일에서 loitering 영역을 
            if self.area_type == "Loitering":
                # 사람이 외부에 있었고, cross_line이 True가 됐고, is_area_approach가 True가 됐을때 진입으로 판단
                # 후 시간재기 시작
                bbox_curr = bbox_polygon
                # prev bbox
                bbox_prev = self.prev_bboxes.get(pid)

                flag = None
                if bbox_prev is not None:
                    flag = determine_bbox_movement_with_crossing(self.area, bbox_prev, bbox_curr)
                    if flag == 'enter':
                        print(f"[{now:.1f}s] ID {pid} entered loitering area.")
                        S["is_line_cross_from_outside"] = True
                # 현재 bbox 저장해두기 (다음 프레임에서 prev로 쓰기)
                self.prev_bboxes[pid] = bbox_curr

                if S["is_line_cross_from_outside"] and is_area_approach:
                    if not S["inside"]:
                        S["inside"] = True
                        S["enter_t"] = now
                        S["loiter_sent"] = False
                        S["loitering_approach"] = True

                inside_pids = [pid for pid, state in self.state.items() if state.get("inside", False)]
                if inside_pids:
                    # 가장 최근에 들어온 사람
                    latest_pid = max(inside_pids, key=lambda pid: self.state[pid]["enter_t"])
                    latest_state = self.state[latest_pid]
                    dwell = now - latest_state["enter_t"]
                    print(dwell)
                    # 2. 알람이 아직 안 울렸고, 체류 시간이 기준을 넘으면 알람
                    # 알람 한번 울리면 더이상 이 if문 실행 안되게 ㄱ
                    if not latest_state.get("loiter_sent", False) and dwell >= LOITER_THRESHOLD:
                        self.alert("LOITERING", self.id_map[latest_pid], now)
                        latest_state["loiter_sent"] = True
                        latest_state["loitering_approach"] = False
            
            elif self.area_type == "Intrusion":
                bbox_curr = bbox_polygon
                # prev bbox
                bbox_prev = self.prev_bboxes.get(pid)

                flag = None
                if bbox_prev is not None:
                    flag = determine_bbox_movement_with_crossing(self.area, bbox_prev, bbox_curr)
                    if flag == 'enter':
                        print(f"[{now:.1f}s] ID {pid} entered intrusion area.")
                        S["is_line_cross_from_outside"] = True
                # 현재 bbox 저장해두기 (다음 프레임에서 prev로 쓰기)
                self.prev_bboxes[pid] = bbox_curr

                if S["is_line_cross_from_outside"] and is_area_approach:
                    if not S["inside"]:
                        S["inside"] = True
                        S["enter_t"] = now
                        S["intrusion_sent"] = False
                        self.alert("INTRUSION", self.id_map[pid], now)
                        S["intrusion_sent"] = True
