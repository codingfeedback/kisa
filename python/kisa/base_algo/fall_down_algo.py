"""
쓰러짐 알고리즘 
"""
from .all_area_algo import AllAreaAlgo
from config import SA_TIME_OFFSET, FALL_RATIO_THRESHOLD
from collections import deque

FALL_VELOCITY_THRESHOLD = 2.5

class FalldownAlgo(AllAreaAlgo):

    @staticmethod
    def process(area, area_type, pid, bbox_curr, bbox_prev, now, state, alert_callback, except_flag):
        """
        객체의 쓰러짐 상태를 2단계로 처리.
        1. 5프레임 연속 수직 하강 감지
        2. 10프레임 연속 낮은 비율 감지
        """
        S = state[pid]

        if "fall_detection_stage" not in S:
            S["fall_detection_stage"] = "velocity_check"
            S["velocity_history"] = deque(maxlen=5)
            S["ratio_history"] = deque(maxlen=10)
            S["fall_sent"] = False
            S["bbox_center_y_history"] = deque(maxlen=3) # 최근 3프레임의 y축 중심점을 저장
            S["last_velocity"] = 0.0

        # 가로세로 비율 계산
        x1, y1, x2, y2 = bbox_curr
        width = x2 - x1
        height = y2 - y1
        if width == 0: return except_flag
        ratio = height / width

        # 수직 하강 속도 계산
        vertical_velocity = 0.0
        if bbox_prev is not None:
            cy_prev = (bbox_prev[1] + bbox_prev[3]) / 2
            cy_curr = (y1 + y2) / 2
            S["bbox_center_y_history"].append(cy_curr)
            vertical_velocity = S["last_velocity"] 
        # ex) 1프레임 bbox와 3프레임 bbox로 값 측정
        if len(S["bbox_center_y_history"]) == 3:
            cy_2f_ago = S["bbox_center_y_history"][0] 
            cy_now = S["bbox_center_y_history"][2]   

            calculated_velocity = cy_now - cy_2f_ago 
            vertical_velocity = calculated_velocity
            S["last_velocity"] = vertical_velocity 

        if S["fall_detection_stage"] == "velocity_check":
            has_fast_drop = vertical_velocity > FALL_VELOCITY_THRESHOLD
            S["velocity_history"].append(has_fast_drop)

            if len(S["velocity_history"]) == 5 and all(S["velocity_history"]):
                print(f"[{now:.1f}s] ID {pid} Stage 1 PASSED: Fast vertical drop detected. Starting ratio check.")
                S["fall_detection_stage"] = "ratio_check"  
                S["ratio_history"].clear() 

            elif not has_fast_drop:
                S["velocity_history"].clear()

        elif S["fall_detection_stage"] == "ratio_check":
            has_low_ratio = ratio < FALL_RATIO_THRESHOLD
            S["ratio_history"].append(has_low_ratio)

            if len(S["ratio_history"]) == 10 and all(S["ratio_history"]):
                if not S.get("fall_sent", False):
                    print(f"[{now:.1f}s] ID {pid} Stage 2 PASSED: FALL DOWN Confirmed.")
                    alert_callback("FALL_DOWN", pid, now + SA_TIME_OFFSET)

                    # 이벤트 남기는 새로운 방식 적용중........
                    stamp_event = AllAreaAlgo.stamp_event("Falldown", now + SA_TIME_OFFSET)
                    AllAreaAlgo.event_list.append(stamp_event)
                    print(f"abcd : {AllAreaAlgo.event_list}")
                    # 이벤트 남기는 새로운 방식 적용중........

                    S["fall_sent"] = True
                
                S["fall_detection_stage"] = "velocity_check"
                S["velocity_history"].clear()
                S["ratio_history"].clear()

        return except_flag
    
