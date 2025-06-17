import os
import xml.etree.ElementTree as ET
import csv

# GT XML directory
gt_dir = r"D:\Git_repo\projects\finetree_cv2_aicam\python\kisa\output\GT\dist"

def time_to_seconds(time_str):
    """Convert HH:MM:SS to seconds."""
    h, m, s = map(int, time_str.strip().split(":"))
    return h * 3600 + m * 60 + s

# Store rows: [filename, video_duration, video_duration_sec, alarm_start_time, alarm_start_time_sec]
results = []

for filename in os.listdir(gt_dir):
    if filename.lower().endswith(".xml"):
        file_path = os.path.join(gt_dir, filename)
        try:
            tree = ET.parse(file_path)
            root = tree.getroot()
            
            # Extract video duration
            duration_elem = root.find(".//Header/Duration")
            if duration_elem is not None:
                duration_str = duration_elem.text.strip()
                duration_sec = time_to_seconds(duration_str)
            else:
                duration_str = "N/A"
                duration_sec = ""

            # Extract all alarm start times
            alarms = root.findall(".//Alarm")
            if alarms:
                for alarm in alarms:
                    start_elem = alarm.find("StartTime")
                    if start_elem is not None:
                        start_str = start_elem.text.strip()
                        start_sec = time_to_seconds(start_str)
                        results.append([filename, duration_str, duration_sec, start_str, start_sec])
                    else:
                        results.append([filename, duration_str, duration_sec, "N/A", ""])
            else:
                results.append([filename, duration_str, duration_sec, "No <Alarm>", ""])
        except Exception as e:
            results.append([filename, "Error", "", "", str(e)])

# Print
for row in results:
    print(f"{row[0]:40}  Duration: {row[1]:8} ({row[2]}s) | StartTime: {row[3]:8} ({row[4]}s)")

# Save to CSV
# with open("gt_duration_starttime.csv", "w", newline='') as f:
#     writer = csv.writer(f)
#     writer.writerow(["Filename", "VideoDuration", "VideoDuration_sec", "AlarmStartTime", "AlarmStartTime_sec"])
#     writer.writerows(results)