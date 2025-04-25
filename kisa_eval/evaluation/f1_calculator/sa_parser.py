from lxml import etree
from evaluation.utils.time_utils import time_to_seconds

def parse_sa_file(path):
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