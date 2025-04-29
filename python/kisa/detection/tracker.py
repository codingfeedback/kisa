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
        self.state = defaultdict(lambda: {
            "inside": False,
            "enter_t": None,
            "intrusion_sent": False,
            "loiter_sent": False,
        })
        # intrusion_active: 영역 단위 침입 상태
        self.intrusion_active = False
        self.intrusion_disp_id = None

    # --------------------------------------------------------
    def update(self, yolo_res, frame_idx, fps):
        now = frame_idx / fps # 동영상 기준 시간(초)

        # 1) 현재 프레임 사람(box)마다 처리
        for b in yolo_res.boxes:
            if int(b.cls) != 0 or b.id is None:
                continue
            pid = int(b.id)
            x1, y1, x2, y2 = map(int, b.xyxy.cpu().numpy()[0])
            cx, cy = (x1 + x2) // 2, y2 # 발 위치

            # # 바운딩 박스의 네 모서리
            # box_corners = np.array([[x1, y1], [x2, y1], [x2, y2], [x1, y2]])
            # inside_points = [cv2.pointPolygonTest(self.area, (float(x), float(y)), False) >= 0 for x, y in box_corners]
            # inside = all(inside_points) # 모두 영역 내부에 있으면 True
            inside = is_inside(self.area, float(cx), float(cy))

            if pid not in self.id_map:
                matched_pid = self._find_matching_pid(cx, cy)
                if matched_pid is not None:
                    self.id_map[pid] = self.id_map[matched_pid]
                    self.state[pid] = self.state[matched_pid]
                    del self.state[matched_pid]
                else:
                    self.id_map[pid] = self.next_disp
                    self.next_disp += 1

            S = self.state[pid]

            # ---------- 침입(INTRUSION): 라인 크로싱 방식 ----------
            if self.area_type == "Intrusion":
                # 영역 단위로 intrusion_active 관리
                if inside and not self.intrusion_active:
                    # 최초 진입(영역 내 아무도 없을 때)
                    self.alert("INTRUSION", self.id_map[pid], now)
                    self.intrusion_active = True
                    self.intrusion_disp_id = self.id_map[pid]
                elif not inside and S["inside"] and self.intrusion_active and self.intrusion_disp_id == self.id_map[pid]:
                    # 이탈(마지막 사람이 나갈 때)
                    self.alert("INTRUSION_EXIT", self.id_map[pid], now)
                    self.intrusion_active = False
                    self.intrusion_disp_id = None

            # ---------- 배회(LOITERING) 로직 ----------
            # 진입 / 이탈 판정
            if inside and not S["inside"]:
                S["inside"] = True
                S["enter_t"] = now
                S["intrusion_sent"] = False
                S["loiter_sent"] = False
            elif not inside and S["inside"]:
                if self.area_type == "Intrusion" and S["intrusion_sent"]:
                    self.alert("INTRUSION_EXIT", self.id_map[pid], now)
                elif self.area_type == "Loitering" and S["loiter_sent"]:
                    self.alert("LOITERING_EXIT", self.id_map[pid], now)
                S["inside"] = False
                S["enter_t"] = None

            # 배회(10초 이상)
            if self.area_type == "Loitering" and S["inside"]:
                dwell = now - S["enter_t"]
                if not S["loiter_sent"] and dwell >= LOITER_THRESHOLD:
                    self.alert("LOITERING", self.id_map[pid], now)
                    S["loiter_sent"] = True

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
