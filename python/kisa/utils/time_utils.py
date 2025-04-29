def time_to_seconds(time_str):
    # 예: "00:03:10" → 190
    h, m, s = map(int, time_str.strip().split(":"))
    return h * 3600 + m * 60 + s

def seconds_to_time(seconds):
    """초 단위 시간을 HH:MM:SS 형식으로 변환"""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"