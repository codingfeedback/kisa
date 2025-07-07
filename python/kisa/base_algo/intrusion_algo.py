from .all_area_algo import AllAreaAlgo
from utils.utils import calculate_intersection_ratio, determine_bbox_movement_with_crossing
from config import LOITER_THRESHOLD, IOU_MATCH_THERSHOLD, EXCEPT_IOU_MATCH_THERSHOLD, EXCEPT_FRAME_COUNT, SA_TIME_OFFSET

class IntrusionAlgo(AllAreaAlgo):
    """침입 영역 처리 전략"""
    
    @staticmethod
    def process(area, area_type, pid, bbox_curr, bbox_prev, now, state, alert_callback, except_flag):
        S = state[pid]
        is_area_approach = IOU_MATCH_THERSHOLD <= calculate_intersection_ratio(bbox_curr, area) <= 1.0
        is_area_approach_except = EXCEPT_IOU_MATCH_THERSHOLD <= calculate_intersection_ratio(bbox_curr, area) <= 1.0
        flag = None
        if bbox_prev is not None:
            flag = determine_bbox_movement_with_crossing(area, bbox_prev, bbox_curr)
            if flag == 'enter':
                print(f"[{now:.1f}s] ID {pid} entered intrusion area.")
                S["is_line_cross_from_outside"] = True
        
        if S["is_line_cross_from_outside"] and is_area_approach:
            if not S["inside"]:
                S["inside"] = True
                S["enter_t"] = now
                alert_callback("INTRUSION", pid, now + SA_TIME_OFFSET)
                S["intrusion_sent"] = True
                except_flag = True
        

        if not except_flag and not S["is_line_cross_from_outside"] and is_area_approach_except:
            if bbox_prev is not None:
                S["except_cnt"] += 1
                if S["except_cnt"] == EXCEPT_FRAME_COUNT:
                    S["enter_t"] = now
                    alert_callback("INTRUSION", pid, now + SA_TIME_OFFSET)
                    S["intrusion_sent"] = True
                    except_flag = True

        return except_flag
    
    @staticmethod
    def post_process(area, now, state, alert_callback):
        # 침입 후처리 로직 없음.
        pass