import xml.etree.ElementTree as ET


def compute_f1(match_result):
    tp = len(match_result["tp"])
    fn = len(match_result["fn"])
    fp = len(match_result["fp"])

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1_score": f1
    }


def parse_gt_file(path):
    tree = ET.parse(path)
    root = tree.getroot()
    events = []

    for alarm in root.findall(".//Alarm"):
        label = alarm.findtext("AlarmDescription", default="Unknown")
        start_time = alarm.findtext("StartTime", default="00:00:00")
        h, m, s = map(int, start_time.split(":"))
        start_time_sec = h * 3600 + m * 60 + s

        events.append({
            "class": label,
            "start_time_sec": start_time_sec
        })

    return events


def parse_sa_file(path):
    tree = ET.parse(path)
    root = tree.getroot()
    events = []

    for alarm in root.findall(".//Alarm"):
        label = alarm.findtext("AlarmDescription", default="Unknown")
        start_time = alarm.findtext("StartTime", default="00:00:00")
        h, m, s = map(int, start_time.split(":"))
        start_time_sec = h * 3600 + m * 60 + s

        events.append({
            "class": label,
            "start_time_sec": start_time_sec
        })

    return events