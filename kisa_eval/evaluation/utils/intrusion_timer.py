class IntrusionTracker:
    def __init__(self):
        self.latest_event = None  # 가장 마지막 침입자 기록

    def update(self, person_id, is_inside, current_sec):
        if is_inside:
            # 사람이 침입 영역 안에 들어오면
            self.latest_event = {
                "id": person_id,
                "start_time_sec": current_sec,
                "duration_sec": 1  # 침입은 1초 고정
            }

    def get_events(self):
        if self.latest_event:
            return [self.latest_event]
        else:
            return []