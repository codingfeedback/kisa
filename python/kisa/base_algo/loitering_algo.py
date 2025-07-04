from .all_area_algo import AllAreaAlgo
from utils.utils import calculate_intersection_ratio, determine_bbox_movement_with_crossing


class LoiteringAlgo(AllAreaAlgo):
    """
    배회 영역 처리
    """
    LOITER_THRESHOLD = 10.0

    @staticmethod
    def process(area, pid, bbox_curr, bbox_prev, now, state, alert_callback, except_flag):
        S = state[pid]
        is_area_approach = 0.95 <= calculate_intersection_ratio(bbox_curr, area) <= 1.0
        flag = None

        if bbox_prev is not None:
            flag = determine_bbox_movement_with_crossing(area, bbox_prev, bbox_curr)

            if flag == "enter":
                S["is_line_cross_from_outside"] = True
                except_flag = True

        if S["is_line_cross_from_outside"] and is_area_approach:
            if not S["inside"]:
                print(f"[{now:.1f}s] ID {pid} entered loitering area.")
                S["inside"] = True
                S["enter_t"] = now

        if not except_flag and not S["is_line_cross_from_outside"] and is_area_approach:
            if bbox_prev is not None:
                S["except_cnt"] += 1
                if S["except_cnt"] == 30:
                    S["inside"] = True
                    S["enter_t"] = now
                    except_flag = True
                        
        return except_flag
    
    @staticmethod
    def post_process(now, state, alert_callback):
        inside_pids = [pid for pid, s in state.items() if s.get("inside", False)]
        if inside_pids:
            latest_pid = max(inside_pids, key=lambda pid: state[pid]["enter_t"])
            latest_state = state[latest_pid]
            dwell = now - latest_state["enter_t"]
            
            if not latest_state.get("loiter_sent", False) and dwell >= LoiteringAlgo.LOITER_THRESHOLD:
                alert_callback("LOITERING", latest_pid, now + 1)
                latest_state["loiter_sent"] = True