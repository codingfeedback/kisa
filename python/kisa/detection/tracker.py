# tracker.py ── 영역 체류 시간 · IN/OUT 이벤트 관리
from collections import defaultdict
import time, cv2, numpy as np
from utils.utils import Area_A1, Area_A2, is_inside

MISSING_THRESH, ENTER_THRESH = 30, 6   # 프레임 단위
INTRUSION_GRACE = 2.0      # 이벤트 시작 후 2초 내 정상 검출
LOITER_THRESHOLD = 10.0    # 10초 이상 체류 → 배회
LOITER_GRACE    = 10.0     # 이벤트 시작 후 10초 내 정상 검출

class ZoneTracker:
    def __init__(self, alert_cb, area_poly, area_type):
        self.id_map = {}           # raw → disp
        self.next_disp = 1
        self.hist = defaultdict(list)  # disp → [(x,y,t)]
        self.times = {}            # disp → dict
        self.area1 = {"in":0,"out":0,"now":set()}
        self.area2 = {"in":0,"out":0,"now":set()}
        self.alert_cb = alert_cb   # 콜백(영역명, disp_id)
        self.alert = alert_cb       # MainWindow._alert
        self.area  = area_poly      # np.ndarray([[x,y]...])
        self.area_type = area_type
        self.state = defaultdict(lambda: {
            "inside": False,
            "enter_t": None,
            "intrusion_sent": False,
            "loiter_sent": False,
        })

    # --------------------------------------------------------
    def update(self, yolo_res, frame_idx, fps):
        now = frame_idx / fps   # 동영상 기준 시간(초)

        # 1) 현재 프레임 사람(box)마다 처리
        for b in yolo_res.boxes:
            if int(b.cls) != 0 or b.id is None:
                continue
            pid = int(b.id)
            # x1,y1,x2,y2 = map(int, b.xyxy[0])
            x1, y1, x2, y2 = map(int, b.xyxy.cpu().numpy()[0])
            cx, cy = (x1+x2)//2, y2           # 발 위치
            inside = cv2.pointPolygonTest(self.area,(cx,cy),False) >= 0
            if pid not in self.id_map:
                self.id_map[pid] = self.next_disp
                self.next_disp += 1

            S = self.state[pid]

            # ---------- 진입 / 이탈 판정 ----------
            if inside and not S["inside"]:
                # 최초 진입
                S["inside"]   = True
                S["enter_t"]  = now
                S["intrusion_sent"] = False
                S["loiter_sent"]    = False

                # 침입 경보 즉시(이벤트 시작 시)
                if self.area_type == "Intrusion":
                    self.alert("INTRUSION", self.id_map[pid], now)        # === 침입 알림 ===
                    S["intrusion_sent"] = True

            elif not inside and S["inside"]:
                # 영역에서 나감 → 상태 리셋
                if self.area_type == "Loitering" and S["loiter_sent"]:
                    # 배회 중 이탈 시 이벤트 발생
                    self.alert("LOITERING_EXIT", self.id_map[pid], now)  # === 배회 이탈 알림 ===
                S["inside"] = False
                S["enter_t"] = None

            # ---------- 배회(10초 이상) ----------
            if self.area_type == "Loitering" and S["inside"]:
                dwell = now - S["enter_t"]
                if not S["loiter_sent"] and dwell >= LOITER_THRESHOLD:
                    self.alert("LOITERING", self.id_map[pid], now)   # === 배회 알림 ===
                    S["loiter_sent"] = True

        # 2) 오래 안 보이는 PID 정리(선택)
        # self._garbage_collect(now)

    # --------------------------------------------------------
    # def _garbage_collect(self, now, ttl=5):
    #     """최근 ttl초 동안 업데이트 안 된 PID 제거(옵션)"""
    #     remove = [pid for pid,s in self.state.items()
    #               if s["enter_t"] and now - s["enter_t"] > 60]
    #     for pid in remove:
    #         self.state.pop(pid, None)