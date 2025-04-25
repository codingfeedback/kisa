def time_to_seconds(time_str):
    # 예: "00:03:10" → 190
    h, m, s = map(int, time_str.strip().split(":"))
    return h * 3600 + m * 60 + s

def seconds_to_time(sec):
    h = sec // 3600
    m = (sec % 3600) // 60
    s = sec % 60
    return f"{h:02d}:{m:02d}:{s:02d}"