##f1_calculator.py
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
        inout, direction = extract_inout_with_direction(alarm)

        h, m, s = map(int, start_time.split(":"))
        start_time_sec = h * 3600 + m * 60 + s

        events.append({
            "class": label,
            "start_time_sec": start_time_sec,
            "direction": direction,
            "inout": inout
        })

    return events


def parse_sa_file(path):
    tree = ET.parse(path)
    root = tree.getroot()
    events = []

    for alarm in root.findall(".//Alarm"):
        label = alarm.findtext("AlarmDescription", default="Unknown")
        start_time = alarm.findtext("StartTime", default="00:00:00")
        inout, direction = extract_inout_with_direction(alarm)

        h, m, s = map(int, start_time.split(":"))
        start_time_sec = h * 3600 + m * 60 + s

        events.append({
            "class": label,
            "start_time_sec": start_time_sec,
            "direction": direction,
            "inout": inout
        })

    return events


def extract_inout_with_direction(alarm_elem):
    """
    Alarm에서 in/out 관련 숫자 추출
    - 정확한 태그 이름만 기준으로 추출 (Ingress, Egress, InCount, OutCount)
    - 값이 1 이상일 경우만 유효
    - 반환값: (count as str, direction as 'In' or 'Out')
    """
    for child in alarm_elem:
        tag = child.tag
        text = (child.text or "").strip()
        if not text.isdigit():
            continue
        count = int(text)
        if count <= 0:
            continue

        if tag in ["Ingress", "InCount"]:
            return str(count), "In"
        elif tag in ["Egress", "Outgress","OutCount"]:
            return str(count), "Out"
    return "", ""