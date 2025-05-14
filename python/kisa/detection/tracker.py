# tracker.py ── 영역 체류 시간 · IN/OUT 이벤트 관리

from collections import defaultdict
import time, cv2, numpy as np
from utils.utils import calculate_intersection_ratio, determine_bbox_movement_with_crossing

LOITER_THRESHOLD = 10.0 # 10초 이상 체류 → 배회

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
        })

    # --------------------------------------------------------
    def update(self, yolo_res, frame_idx, fps):
        now = frame_idx / fps # 동영상 기준 시간(초)
        # now = time.time() - self.start_time
        self.last_boxes = yolo_res

        # 1) 현재 프레임 사람(box)마다 처리
        for b in yolo_res:
            if int(b.cls) != 0 or b.id is None:
                continue
            pid = int(b.id)
            x1, y1, x2, y2 = map(int, b.xyxy.cpu().numpy()[0])
            bbox_polygon = [x1, y1, x2, y2]

            center_cx, center_cy = (x1 + x2) // 2, (y1 + y2) // 2

            # id switching 방지
            if pid not in self.id_map:
                matched_pid = self._find_matching_pid(center_cx, center_cy)
                if matched_pid is not None:
                    self.id_map[pid] = self.id_map[matched_pid]
                    self.state[pid] = self.state[matched_pid]
                    del self.state[matched_pid]
                else:
                    self.id_map[pid] = self.next_disp
                    self.next_disp += 1

            S = self.state[pid]

            if self.area_type == "Loitering" or self.area_type == "Intrusion":
                # IOU기반 사람 진입 판단
                # area&person 교차영역/ person 전체 박스
                
                # 0.9 ~ 0.95 사이의 적당한 값 찾으면 될것같음
                # 좁은 영역에서 너무 높은값을 쓰면 진입판단을 놓치는 경우가 있음
                # 반대로 값이 너무 낮으면 진입판단을 너무 일찍해버려서 GT파일의 alarm start time과 비교했을때
                # 1~3초정도 일찍 alarm start time이 찍힘 이 경우 2초까지는 통과지만 3초부터 불통이기에 값을 너무 낮추면 안된다고 생각
                is_area_approach = 0.95 <= calculate_intersection_ratio(bbox_polygon, self.area) <= 1
            
            # --- 배회(Loitering) 진입 | 이탈 ---
            # 라인 crossing 순간에만 True
            # Loitering 영역 처리
            # .map파일에서 loitering 영역을 
            if self.area_type == "Loitering":
                bbox_curr = bbox_polygon
                # prev bbox
                bbox_prev = self.prev_bboxes.get(pid)
                flag = None
                if bbox_prev is not None:
                    # 사람이 외부에서 내부로 진입했는지 판단하는 함수
                    # area 외부에서 내부로 진입했다면 pid state 의 is_line_cross_from_outside 값을 True로
                    flag = determine_bbox_movement_with_crossing(self.area, bbox_prev, bbox_curr)
                    if flag == 'enter':
                        print(f"[{now:.1f}s] ID {pid} entered loitering area.")
                        S["is_line_cross_from_outside"] = True
                # 현재 bbox 저장해두기 (다음 프레임에서 prev로 쓰기)
                self.prev_bboxes[pid] = bbox_curr
                # is_line_cross_from_outside가 True이고 IOU가 95프로 이상이라면 진입으로 판단
                # "inside" => True
                # 진입까지는 intrusion도 동일
                if S["is_line_cross_from_outside"] and is_area_approach:
                    if not S["inside"]:
                        S["inside"] = True
                        S["enter_t"] = now
                        S["loiter_sent"] = False

                # 
                inside_pids = [pid for pid, state in self.state.items() if state.get("inside", False)]
                if inside_pids:
                    # 가장 최근에 들어온 사람
                    latest_pid = max(inside_pids, key=lambda pid: self.state[pid]["enter_t"])
                    latest_state = self.state[latest_pid]
                    dwell = now - latest_state["enter_t"]
                    # 2. 알람이 아직 안 울렸고, 체류 시간이 기준을 넘으면 알람
                    # 알람 한번 울리면 더이상 이 if문 실행 안되게 ㄱ
                    if not latest_state.get("loiter_sent", False) and dwell >= LOITER_THRESHOLD:
                        self.alert("LOITERING", self.id_map[latest_pid], now)
                        latest_state["loiter_sent"] = True
            
            # 침입 알람은 진입하는 그 즉시 알람을 울리지만, 1~2초정도 뒤에 알람을 울려도 괜찮을것같음
            # -2초 +10 초까지 허용이니까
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

    # ---------- id switching을 최소화하기 위한 함수 ---------------
    # 영역에 진입할때 id switching이 되면 시나리오가 깨지는 현상 방지
    def _find_matching_pid(self, cx, cy, max_distance=25):
        """이전 pid 중에서 현재 위치와 가까운 pid를 찾음"""
        for pid, state in self.state.items():
            if "last_cx" in state and "last_cy" in state:
                distance = np.sqrt((cx - state["last_cx"])**2 + (cy - state["last_cy"])**2)
                if distance <= max_distance:
                    return pid
        return None