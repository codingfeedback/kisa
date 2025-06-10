from collections import defaultdict
import time, cv2, numpy as np
from utils.utils import calculate_intersection_ratio, determine_bbox_movement_with_crossing, except_situation_func

LOITER_THRESHOLD = 10.0 # 10초 이상 체류 → 배회

class KISA_ALGO:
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
        self.except_flag = False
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
        # print(now)
        # now = time.time() - self.start_time

        if len(yolo_res) != 0:
            self.last_boxes = yolo_res
            # 1) 현재 프레임 사람(box)마다 처리
            for b in yolo_res:

                x1, y1, x2, y2 = map(int, b['bbox'])
                pid = int(b['track_id'])
                bbox_polygon = [x1, y1, x2, y2]
                
                S = self.state[pid]
                
                # IOU기반 사람 진입 판단
                # area&person 교차영역/ person 전체 박스
                
                # 0.9 ~ 0.95 사이의 적당한 값 찾으면 될것같음
                # 좁은 영역에서 너무 높은값을 쓰면 진입판단을 놓치는 경우가 있음
                # 반대로 값이 너무 낮으면 진입판단을 너무 일찍해버려서 GT파일의 alarm start time과 비교했을때
                # 1~3초정도 일찍 alarm start time이 찍힘 이 경우 2초까지는 통과지만 3초부터 불통이기에 값을 너무 낮추면 안된다고 생각
                # intrusion의 경우 threshold값 낮추고 alarm을 4초 뒤에 울리게 하기 
                # 이유 : intrusion영역이 가끔 매우 좁게 나오는경우가 있어서 0.95값을 충족하지 못할때가 있음.
                # 결과 : 아예 값을 낮춰버리고 GT파일보다 일찍 울리게끔 한 다음 start_time에 4초 더해서 값 최대한 맞추기
                if self.area_type == "Loitering":
                    is_area_approach = 0.95 <= calculate_intersection_ratio(bbox_polygon, self.area) <= 1.0
                elif self.area_type == "Intrusion":
                    is_area_approach = 0.95 <= calculate_intersection_ratio(bbox_polygon, self.area) <= 1.0
                
                # --- 배회(Loitering) 진입 | 이탈 ---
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
                            self.except_flag = True
                    # 현재 bbox 저장해두기 (다음 프레임에서 prev로 쓰기)
                    self.prev_bboxes[pid] = bbox_curr
                    # is_line_cross_from_outside가 True이고 IOU가 95프로 이상이라면 진입으로 판단
                    # "inside" => True
                    # 진입까지는 intrusion도 동일
                    if S["is_line_cross_from_outside"] and is_area_approach:
                        if not S["inside"]:
                            S["inside"] = True
                            S["enter_t"] = now

                    if not self.except_flag and not S["is_line_cross_from_outside"] and is_area_approach:
                        if bbox_prev is not None:  
                            if except_situation_func(self.area, bbox_prev, bbox_curr):
                                S["enter_t"] = now
                                self.alert("LOITERING", pid, now + 10)
                                S["loiter_sent"] = True
                                self.except_flag = True

                    inside_pids = [pid for pid, state in self.state.items() if state.get("inside", False)]
                    # print(f"inside_pids : {inside_pids}")
                    if inside_pids:
                        # 가장 최근에 들어온 사람
                        latest_pid = max(inside_pids, key=lambda pid: self.state[pid]["enter_t"])
                        latest_state = self.state[latest_pid]
                        dwell = now - latest_state["enter_t"]
                        # print(f"last pid stay time : {latest_pid} : {dwell}")
                        # 2. 알람이 아직 안 울렸고, 체류 시간이 기준을 넘으면 알람
                        # 알람 한번 울리면 더이상 이 if문 실행 안되게 ㄱ
                        if not latest_state.get("loiter_sent", False) and dwell >= LOITER_THRESHOLD:
                            self.alert("LOITERING", latest_pid, now)
                            latest_state["loiter_sent"] = True
                
                # --- 침입(Intrusion) 진입 | 이탈 ---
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
                            self.except_flag = True
                    # 현재 bbox 저장해두기 (다음 프레임에서 prev로 쓰기)
                    self.prev_bboxes[pid] = bbox_curr
                    # print(f"area => {self.area}, bbox => {bbox_polygon}, {calculate_intersection_ratio(bbox_polygon, self.area)}")
                    if S["is_line_cross_from_outside"] and is_area_approach:
                        if not S["inside"]:
                            S["inside"] = True
                            S["enter_t"] = now
                            self.alert("INTRUSION", pid, now)
                            S["intrusion_sent"] = True

                    # 예외상황 catch
                    # 영역 경계 바로 앞에 장애물이 있어 determine_bbox_movement_with_crossing 함수로 인한 flag가 True로 안변하는 경우
                    # ( determine_bbox_movement_with_crossing 가 True가 되려면 
                    #   pid가 유지된 상태로 영역 밖에서 (first_frame) 안으로 들어올때 (second_frame) 
                    #   두 프레임 모두 detecting이 돼야하는데 id가 바뀐상태로 area에 바로 진입하는 경우  )
                    # 최후의 수단
                    if not self.except_flag and not S["is_line_cross_from_outside"] and is_area_approach:
                        if bbox_prev is not None:  
                            if except_situation_func(self.area, bbox_prev, bbox_curr):
                                S["enter_t"] = now
                                self.alert("INTRUSION", pid, now)
                                S["intrusion_sent"] = True
        else:
            self.last_boxes = []