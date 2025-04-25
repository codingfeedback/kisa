class LoiteringTracker:
    def __init__(self, required_duration_sec=10):
        self.required_duration = required_duration_sec
        self.entry_times = {}      # person_id -> first entry time
        self.last_seen = {}        # person_id -> last seen time
        self.events = []           # list of dicts

    def update(self, person_id, is_inside, current_sec):
        if is_inside:
            if person_id not in self.entry_times:
                # 처음 진입한 시간 기록
                self.entry_times[person_id] = current_sec
            self.last_seen[person_id] = current_sec

        else:
            if person_id in self.entry_times:
                duration = self.last_seen[person_id] - self.entry_times[person_id]

                if duration >= self.required_duration:
                    start_time = self.entry_times[person_id] + self.required_duration
                    event_duration = duration - self.required_duration

                    self.events.append({
                        "id": person_id,
                        "start_time_sec": start_time,
                        "duration_sec": event_duration
                    })

                # 상태 초기화
                self.entry_times.pop(person_id, None)
                self.last_seen.pop(person_id, None)

    def get_events(self):
        if not self.events:
            return []

        latest_event = max(self.events, key=lambda x: x["start_time_sec"])
        return [latest_event]
