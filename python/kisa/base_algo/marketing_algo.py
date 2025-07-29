from .all_area_algo import AllAreaAlgo
from utils.utils import calculate_intersection_ratio, determine_bbox_movement_with_crossing
from config import IOU_MATCH_THERSHOLD, OUT_MATCH_THRESHOLD

class MarketingAlgo(AllAreaAlgo):
    """
    마케팅 영역 처리
    B -> A == OUT
    A -> B == IN
    OUT, IN 이벤트 일어난 시각 기록해야함
    Count값은 1씩 증가

    SA 기록 예시 )
    <StartTime>00:03:14</StartTime>
    <AlarmDescription>PeopleCounting</AlarmDescription>
    <OutCount>1</OutCount> or <InCount>1</InCount>
    """
    
    OUT_COUNT = 0
    IN_COUNT = 0
    INGRESS_COUNT = 0
    OUTGRESS_COUNT = 0

    @classmethod
    def reset_counts(cls):
        cls.OUT_COUNT = 0
        cls.IN_COUNT = 0
        cls.INGRESS_COUNT = 0
        cls.OUTGRESS_COUNT = 0

    @staticmethod
    def marketing_process(areas, area_types, pid, bbox_curr, bbox_prev, current_time, state):

        S = state[pid]
        IN_area = None
        OUT_area = None
        Queue_area = None
    
        for area, area_type in zip(areas, area_types):
            if area_type == "PeopleCountingA":
                OUT_area = area
            elif area_type == "PeopleCountingB":
                IN_area = area
            elif area_type == "Queueing":
                Queue_area = area

        if IN_area is not None and OUT_area is not None:
            # print(f"IN_area : {IN_area}, OUT_area : {OUT_area}")
            in_area_cross = determine_bbox_movement_with_crossing(IN_area, bbox_prev, bbox_curr)
            out_area_cross = determine_bbox_movement_with_crossing(OUT_area, bbox_prev, bbox_curr)
            # print(f"in_area_cross : {in_area_cross}, out_area_cross : {out_area_cross}")
            if in_area_cross == "exit":
                S["B_area_exit"] = True
            if in_area_cross == "enter":
                S["B_area_enter"] = True
            if out_area_cross == "exit":
                S["A_area_exit"] = True
            if out_area_cross == "enter":
                S["A_area_enter"] = True
        
        if S["B_area_exit"] and S["A_area_enter"]:
            MarketingAlgo.OUT_COUNT += 1
            S["B_area_exit"] = False
            S["A_area_enter"] = False
            print(f"{pid} : OUT || out_count : {MarketingAlgo.OUT_COUNT}")

            # 마케팅 event list에 추가
            stamp_event = MarketingAlgo.stamp_event("PoepleCounting", current_time, "OutCount", MarketingAlgo.OUT_COUNT)
            AllAreaAlgo.event_list.append(stamp_event)
            print(f"abcd : {AllAreaAlgo.event_list}")

        if S["A_area_exit"] and S["B_area_enter"]:
            MarketingAlgo.IN_COUNT += 1
            S["A_area_exit"] = False
            S["B_area_enter"] = False
            print(f"{pid} : IN || in_count : {MarketingAlgo.IN_COUNT}")

            # 마케팅 event list에 추가
            stamp_event = MarketingAlgo.stamp_event("PoepleCounting", current_time, "InCount", MarketingAlgo.IN_COUNT)
            AllAreaAlgo.event_list.append(stamp_event)
            print(f"abcd : {AllAreaAlgo.event_list}")
    
        if Queue_area is not None:
            in_queue_area = IOU_MATCH_THERSHOLD <= calculate_intersection_ratio(bbox_curr, area)
            out_queue_area = calculate_intersection_ratio(bbox_curr, area) <= OUT_MATCH_THRESHOLD
            flag = None

            if bbox_prev is not None:
                flag = determine_bbox_movement_with_crossing(area, bbox_prev, bbox_curr)

                if flag == "enter":
                    S["incross_queue_area"] = True
                if flag == "exit":
                    S["outcross_queue_area"] = True

            if not S["in_queue_area"] and S["incross_queue_area"] and in_queue_area:
                S["in_queue_area"] = True
                MarketingAlgo.INGRESS_COUNT += 1
                print(f"Queue ingress count : {MarketingAlgo.INGRESS_COUNT}")

                # 마케팅 event list에 추가
                stamp_event = MarketingAlgo.stamp_event("Queueing", current_time, "Ingress", MarketingAlgo.INGRESS_COUNT)
                AllAreaAlgo.event_list.append(stamp_event)
                print(f"abcd : {AllAreaAlgo.event_list}")

            if not S["out_queue_area"] and S["outcross_queue_area"] and out_queue_area:
                S["out_queue_area"] = True
                MarketingAlgo.OUTGRESS_COUNT += 1
                print(f"Queue outgress count : {MarketingAlgo.OUTGRESS_COUNT}")

                # 마케팅 event list에 추가
                stamp_event = MarketingAlgo.stamp_event("Queueing", current_time, "Outgress", MarketingAlgo.OUTGRESS_COUNT)
                AllAreaAlgo.event_list.append(stamp_event)
                print(f"abcd : {AllAreaAlgo.event_list}")
             

    @staticmethod
    def stamp_event(event_type, timestamp, stamp_type, num):       

        return {
            "StartTime" : timestamp,
            "AlarmDescription" : event_type,
            stamp_type : num,
        }        