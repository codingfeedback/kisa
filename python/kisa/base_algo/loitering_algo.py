from .all_area_algo import AllAreaAlgo
from utils.utils import calculate_intersection_ratio, determine_bbox_movement_with_crossing
from config import LOITER_THRESHOLD, IOU_MATCH_THERSHOLD, EXCEPT_IOU_MATCH_THERSHOLD, EXCEPT_FRAME_COUNT, SA_TIME_OFFSET
class LoiteringAlgo(AllAreaAlgo):
    """
    배회 영역 처리
    """
    @staticmethod
    def process(area, area_type, pid, bbox_curr, bbox_prev, now, state, alert_callback, except_flag):
        S = state[pid]
        is_area_approach = IOU_MATCH_THERSHOLD <= calculate_intersection_ratio(bbox_curr, area) <= 1.0
        is_area_approach_except = EXCEPT_IOU_MATCH_THERSHOLD <= calculate_intersection_ratio(bbox_curr, area) <= 1.0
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

        if not except_flag and not S["is_line_cross_from_outside"] and is_area_approach_except:
            if bbox_prev is not None:
                S["except_cnt"] += 1
                if S["except_cnt"] == EXCEPT_FRAME_COUNT:
                    print("except loitering count start!")
                    S["inside"] = True
                    S["enter_t"] = now
                    except_flag = True

        return except_flag

    @staticmethod
    def post_process(area, now, state, alert_callback):
        inside_pids = [pid for pid, s in state.items() if s.get("inside", False)]
        if inside_pids:
            latest_pid = max(inside_pids, key=lambda pid: state[pid]["enter_t"])
            latest_state = state[latest_pid]
            dwell = now - latest_state["enter_t"]

            if not latest_state.get("loiter_sent", False) and dwell >= LOITER_THRESHOLD:
                alert_callback("LOITERING", latest_pid, now + SA_TIME_OFFSET)

                # 이벤트 남기는 새로운 방식 적용중........
                stamp_event = AllAreaAlgo.stamp_event("Loitering", now + SA_TIME_OFFSET)
                AllAreaAlgo.event_list.append(stamp_event)
                print(f"abcd : {AllAreaAlgo.event_list}")
                # 이벤트 남기는 새로운 방식 적용중........

                latest_state["loiter_sent"] = True