from collections import defaultdict
import time, cv2, numpy as np
from .loitering_algo import LoiteringAlgo
from .intrusion_algo import IntrusionAlgo
from .marketing_algo import MarketingAlgo
from .fall_down_algo import FalldownAlgo


class KISA_ALGO:
    def __init__(self, alert_cb, areas, area_types, parent_start_time):
        # self.start_time = time.time()
        self.start_time = parent_start_time
        self.id_map = {} # raw → disp
        self.next_disp = 1
        self.hist = defaultdict(list) # disp → [(x,y,t)]
        self.times = {} # disp → dict
        self.alert = alert_cb # MainWindow._alert
        self.areas = areas # np.ndarray([[x,y]...])
        self.area_types = area_types
        self.last_boxes = []
        self.loitering_active = False
        self.prev_bboxes = {}  # 사람 ID별 이전 프레임 bbox 저장용
        self.except_flag = False
        self.state = defaultdict(lambda: {
            # 침입, 배회 적용 state
            "inside": False,
            "enter_t": None,
            "is_line_cross_from_outside": False,
            "intrusion_sent": False,
            "loiter_sent": False,
            "except_cnt": 0,

            # 마케팅 적용 state
            "A_area_enter": False,
            "B_area_enter": False,
            "A_area_exit": False,
            "B_area_exit": False,
            "incross_queue_area": False,
            "outcross_queue_area": False,
            "in_queue_area": False,
            "out_queue_area": False,

            # 쓰러짐 적용 state
            "fall_sent": False,
        })

        # 마케팅 카운팅 변수 초기화
        MarketingAlgo.reset_counts()  # 추가

    # --------------------------------------------------------
    def update(self, tracker_res, current_time):
        self.last_boxes = tracker_res

        # 1️⃣ 먼저 모든 bbox 정보 수집
        current_bboxes = {}
        for b in tracker_res or []:
            if b is None:
                continue
            x1, y1, x2, y2 = map(int, b['bbox'])
            pid = int(b['track_id'])
            bbox_polygon = [x1, y1, x2, y2]
            current_bboxes[pid] = bbox_polygon

        for pid, bbox_curr in current_bboxes.items():
            bbox_prev = self.prev_bboxes.get(pid)

            # 마케팅 영역들을 한 번에 처리
            marketing_areas = []
            marketing_types = []

            for area, area_type in zip(self.areas, self.area_types):
                # 배회
                if area_type == "Loitering":
                    self.except_flag = LoiteringAlgo.process(area, area_type, pid, bbox_curr, bbox_prev, current_time, self.state, self.alert, self.except_flag)
                # 침입
                elif area_type == "Intrusion":
                    self.except_flag = IntrusionAlgo.process(area, area_type, pid, bbox_curr, bbox_prev, current_time, self.state, self.alert, self.except_flag)

                elif area_type in ["PeopleCountingA", "PeopleCountingB", "Queueing"]:
                    marketing_areas.append(area)
                    marketing_types.append(area_type)

            # 마케팅 영역이 있으면 한 번에 처리
            if marketing_areas:
                MarketingAlgo.marketing_process(marketing_areas, marketing_types, pid, bbox_curr, bbox_prev, current_time, self.state)
            
            # 쓰러짐은 DetectArea 하나밖에 없음
            if len(self.areas) == 1 and len(self.area_types) == 1:
                self.except_flag = FalldownAlgo.process(self.areas, self.area_types, pid, bbox_curr, bbox_prev, current_time, self.state, self.alert, self.except_flag)

        # 3️⃣ 후처리
        for area, area_type in zip(self.areas, self.area_types):
            if area_type == "Loitering":
                LoiteringAlgo.post_process(area, current_time, self.state, self.alert)

        # 4️⃣ 마지막에 한 번만 업데이트
        self.prev_bboxes.update(current_bboxes)