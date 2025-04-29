from lxml import etree
from evaluation.utils.time_utils import time_to_seconds

def load_loitering_roi(gt_path):
    """
    GT 파일에서 <Loitering> polygon 불러오기 (배회용)
    """
    tree = etree.parse(gt_path)
    points = tree.findall(".//Loitering/Point")
    polygon = []

    for pt in points:
        x_str, y_str = pt.text.strip().split(",")
        polygon.append((int(x_str), int(y_str)))

    return polygon

def load_scenario(gt_path):
    tree = etree.parse(gt_path)
    root = tree.getroot()
    scenario = root.findtext(".//Scenario")
    if scenario is None:
        return None
    return scenario.strip().lower()

def load_roi(gt_path):
    """
    GT 파일에서 배회/침입 ROI를 불러온다.
    우선순위: Loitering > Intrusion
    return: list of (x, y) tuple
    """
    tree = etree.parse(gt_path)
    root = tree.getroot()

    points = root.findall(".//Loitering/Point")
    if not points:
        points = root.findall(".//Intrusion/Point")

    polygon = []
    for pt in points:
        x_str, y_str = pt.text.strip().split(",")
        polygon.append((int(x_str), int(y_str)))

    return polygon

def load_intrusion_roi(gt_path):
    """
    GT 파일에서 <Intrusion> polygon 불러오기 (침입용)
    """
    tree = etree.parse(gt_path)
    points = tree.findall(".//Intrusion/Point")
    polygon = []

    for pt in points:
        x_str, y_str = pt.text.strip().split(",")
        polygon.append((int(x_str), int(y_str)))

    return polygon

def load_scenario(gt_path):
    tree = etree.parse(gt_path)
    scenario = tree.findtext(".//Scenario")
    return scenario

def parse_gt_file(path):
    tree = etree.parse(path)
    root = tree.getroot()
    filename = root.findtext(".//Filename")

    results = []
    for alarm in root.findall(".//Alarm"):
        start = time_to_seconds(alarm.findtext("StartTime"))
        duration = time_to_seconds(alarm.findtext("AlarmDuration"))
        cls = alarm.findtext("AlarmDescription").lower()

        results.append({
            "filename": filename,
            "class": cls,
            "start_time_sec": start,
            "duration_sec": duration,
            "end_time_sec": start + duration
        })
        
        

    return results