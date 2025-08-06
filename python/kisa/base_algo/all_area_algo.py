from abc import ABC, abstractmethod

class AllAreaAlgo(ABC):
    @abstractmethod
    def process(self, area, area_type, pid, bbox_curr, bbox_prev, now, state, alert_callback, except_flag):
        pass

    @abstractmethod
    def marketing_process(self, areas, area_types, pid):
        pass
    
    @abstractmethod
    def post_process(self, now, state, alert_callback):
        pass

    # [Loitering, Intrusion, Falldown] 이벤트 저장 함수
    @staticmethod
    def stamp_event(event_type, timestamp):

        return {
            "StartTime" : timestamp,
            "AlarmDescription" : event_type,
            "AlarmDuration" : 0,
        }   
    
    # [Loitering, Intrusion, Falldown] 이벤트 저장 리스트
    event_list = []
    

