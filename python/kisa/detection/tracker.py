# tracker.py ── 영역 체류 시간 · IN/OUT 이벤트 관리

from collections import defaultdict
import time, cv2, numpy as np
from utils.utils import is_inside

MISSING_THRESH, ENTER_THRESH = 30, 6 # 프레임 단위

INTRUSION_GRACE = 2.0 # 이벤트 시작 후 2초 내 정상 검출
LOITER_THRESHOLD = 10.0 # 10초 이상 체류 → 배회
LOITER_GRACE = 10.0 # 이벤트 시작 후 10초 내 정상 검출

class ZoneTracker:
    def __init__(self, alert_cb, area_poly, area_type):
        self.id_map = {} # raw → disp
        self.next_disp = 1
        self.hist = defaultdict(list) # disp → [(x,y,t)]
        self.times = {} # disp → dict
        self.alert_cb = alert_cb # 콜백(영역명, disp_id)
        self.alert = alert_cb # MainWindow._alert
        self.area = area_poly # np.ndarray([[x,y]...])
        self.area_type = area_type
        self.loitering_active = False
        self.state = defaultdict(lambda: {
            "inside": False,
            "enter_t": None,
            "intrusion_sent": False,
            "loiter_sent": False,
            "loitering_approach" : False,
        })

    # --------------------------------------------------------
    def update(self, yolo_res, frame_idx, fps):
        now = frame_idx / fps # 동영상 기준 시간(초)
        self.last_boxes = yolo_res

        # 1) 현재 프레임 사람(box)마다 처리
        for b in yolo_res:
            if int(b.cls) != 0 or b.id is None:
                continue
            pid = int(b.id)
            x1, y1, x2, y2 = map(int, b.xyxy.cpu().numpy()[0])

            head_cx, head_cy = (x1 + x2) // 2, y1 # 발 위치
            foot_cx, foot_cy = (x1 + x2) // 2, y2 # 발 위치
            center_cx, center_cy = (x1 + x2) // 2, (y1 + y2) // 2
            
            # 바운딩 박스의 네 모서리
            box_corners = np.array([[x1, y1], [x2, y1], [x2, y2], [x1, y2]])
            inside_points = [is_inside(self.area, float(x), float(y)) for x, y in box_corners]
            is_area_out = any(inside_points) # 모두 영역 내부에 있으면 True

            # 모든 영역 라인 진입
            is_area_approach = is_inside(self.area, float(center_cx), float(center_cy))
            # 모든 영역 라인 이탈 
            # is_area_out = is_inside(self.area, float(foot_cx), float(foot_cy))

            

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

            curr_inside = is_inside(self.area, float(center_cx), float(center_cy))
            prev_inside = S.get("last_inside", False)
            prev_cx = S.get("last_cx", center_cx)
            prev_cy = S.get("last_cy", center_cy)

            # 진입(라인 crossing): 밖→안
            if curr_inside and not prev_inside:
                dx = center_cx - prev_cx
                dy = center_cy - prev_cy

                # 방향 판정
                if abs(dx) > abs(dy):
                    if dx > 0:
                        direction = "left→right"
                    else:
                        direction = "right→left"
                else:
                    if dy > 0:
                        direction = "top→bottom"
                    else:
                        direction = "bottom→top"

                print(f"ID {pid} 진입 방향: {direction}")

                S["inside"] = True
                S["enter_t"] = now
                S["loiter_sent"] = False
                S["loitering_approach"] = True

            # 마지막에 상태 저장
            S["last_inside"] = curr_inside
            S["last_cx"] = center_cx
            S["last_cy"] = center_cy

            # --- 배회(Loitering) 진입 | 이탈 ---
            # 라인 crossing 순간에만 True
            # Loitering 영역 처리
            if self.area_type == "Loitering":
                # 진입(라인 crossing): 밖→안
                if curr_inside and not prev_inside:
                    S["inside"] = True
                    S["enter_t"] = now
                    S["loiter_sent"] = False
                    S["loitering_approach"] = True

                # 이탈(라인 crossing): 안→밖
                elif not curr_inside and prev_inside and S.get("inside", False):
                    if S["loiter_sent"]:
                        self.alert("LOITERING_EXIT", self.id_map[pid], now)
                    S["inside"] = False
                    S["enter_t"] = None
                    S["loitering_approach"] = False

                S["last_inside"] = curr_inside

                # --- 마지막에 들어온 사람만 loitering 알람 ---
                # 1. 영역 내 진입자 중 가장 최근에 들어온 사람 찾기
                inside_pids = [pid for pid, state in self.state.items() if state.get("inside", False)]
                if inside_pids:
                    # 가장 최근에 들어온 사람
                    latest_pid = max(inside_pids, key=lambda pid: self.state[pid]["enter_t"])
                    latest_state = self.state[latest_pid]
                    dwell = now - latest_state["enter_t"]
                    # 2. 알람이 아직 안 울렸고, 체류 시간이 기준을 넘으면 알람
                    if not latest_state.get("loiter_sent", False) and dwell >= LOITER_THRESHOLD:
                        self.alert("LOITERING", self.id_map[latest_pid], now)
                        latest_state["loiter_sent"] = True
                        latest_state["loitering_approach"] = False

                S["last_inside"] = curr_inside
            
            #     # 진입
            #     if is_area_approach and not S.get("inside", False):
            #         S["inside"] = True
            #         S["enter_t"] = now
            #         S["loiter_sent"] = False
            #         S["loitering_approach"] = True
            #     elif not is_area_out and S.get("inside", False):
            #         # 이탈
            #         if S["loiter_sent"]:
            #             self.alert("LOITERING_EXIT", self.id_map[pid], now)
            #         S["inside"] = False
            #         S["enter_t"] = None
            #         S["loitering_approach"] = False  # 이탈 시 False로 해제
            #     if S["inside"] and S["loitering_approach"]:
            #         dwell = now - S["enter_t"]
            #         if not S["loiter_sent"] and dwell >= LOITER_THRESHOLD:
            #             self.alert("LOITERING", self.id_map[pid], now)
            #             S["loiter_sent"] = True
            #             S["loitering_approach"] = False  # 알람 후 False로 해제

            # --- 침입(Intrusion) 진입 | 이탈 ---
            elif self.area_type == "Intrusion":
                # 진입
                if is_area_approach and not S.get("inside", False):
                    S["inside"] = True
                    S["enter_t"] = now
                    S["intrusion_sent"] = False
                    self.alert("INTRUSION", self.id_map[pid], now)
                    S["intrusion_sent"] = True
                
                # 이탈
                elif not is_area_out and S.get("inside", False):
                    if S.get('intrusion_sent', False):
                        self.alert("INTRUSION_EXIT", self.id_map[pid], now)
                    S["inside"] = False
                    S["enter_t"] = None
                    S["intrusion_sent"] = False

    # --------------------------------------------------------
    def _find_matching_pid(self, cx, cy, max_distance=50):
        """이전 pid 중에서 현재 위치와 가까운 pid를 찾음"""
        for pid, state in self.state.items():
            if "last_cx" in state and "last_cy" in state:
                distance = np.sqrt((cx - state["last_cx"])**2 + (cy - state["last_cy"])**2)
                if distance <= max_distance:
                    return pid
        return None

    # --------------------------------------------------------
    # def _garbage_collect(self, now, ttl=5):
    #     """최근 ttl초 동안 업데이트 안 된 PID 제거(옵션)"""
    #     remove = [pid for pid,s in self.state.items()
    #               if s["enter_t"] and now - s["enter_t"] > 60]
    #     for pid in remove:
    #         self.state.pop(pid, None)
