from abc import ABC, abstractmethod

class AllAreaAlgo(ABC):
    @abstractmethod
    def process(self, area, pid, bbox_curr, bbox_prev, now, state, alert_callback, except_flag):
        pass

    @abstractmethod
    def post_process(self, now, state, alert_callback):
        pass

