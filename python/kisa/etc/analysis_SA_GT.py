import os
import csv
import xml.etree.ElementTree as ET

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

def extract_sa_filenames_from_rtsp_xml(rtsp_list_path):
    """Return both .mp4 base filenames and derived _sa.xml filenames"""
    mp4_files = []
    sa_files = []
    tree = ET.parse(rtsp_list_path)
    root = tree.getroot()
    for clip in root.findall(".//Clip"):
        file_node = clip.find("FileName")
        if file_node is not None:
            base = file_node.text.strip()
            if base.endswith('.mp4'):
                base_name = base[:-4]  # remove ".mp4"
                mp4_files.append(base)  # original .mp4 name
                sa_files.append(f"{base_name}_sa.xml")
    return mp4_files, sa_files

def validation_check(csv_path, rtsp_list_path, sa_dir, output_path):
    import glob

    # 1. Load duration info from CSV
    duration_data = []
    with open(csv_path, newline='', encoding='utf-8-sig') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            duration_sec = float(row['duration_sec'])
            duration_data.append(duration_sec)

    # 2. Load SA filenames from RTSP XML
    mp4_files, sa_files = extract_sa_filenames_from_rtsp_xml(rtsp_list_path)

    # 3. Validate and match
    results = []
    for i, duration_sec in enumerate(duration_data):
        lower_bound = duration_sec * 0.35
        upper_bound = duration_sec * 0.65

        if i < len(sa_files):
            sa_path = os.path.join(sa_dir, sa_files[i])
            try:
                tree = ET.parse(sa_path)
                root = tree.getroot()
                start_time_str = root.find(".//Alarm/StartTime").text.strip()
                start_time_sec = time_to_seconds(start_time_str)
                in_range = lower_bound <= start_time_sec <= upper_bound

                results.append([
                    i,
                    mp4_files[i],
                    seconds_to_time(duration_sec),
                    start_time_str,
                    seconds_to_time(lower_bound),
                    seconds_to_time(upper_bound),
                    in_range
                ])
            except Exception as e:
                results.append([
                    i,
                    mp4_files[i],
                    seconds_to_time(duration_sec),
                    "",
                    seconds_to_time(lower_bound),
                    seconds_to_time(upper_bound),
                    f"Error: {e}"
                ])
        else:
            results.append([
                i,
                mp4_files[i],
                seconds_to_time(duration_sec),
                "",
                seconds_to_time(lower_bound),
                seconds_to_time(upper_bound),
                "Missing SA file"
            ])

    # 4. Save result CSV
    with open(output_path, mode='w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([
            "Index",
            "Filename",
            "RTSP_Duration",
            "SA_StartTime",
            "LowerBound35%",
            "UpperBound65%",
            "IsInRange"
        ])
        writer.writerows(results)

    print(f"✅ Done! Matched {len(results)} files. Output saved to: {output_path}")


if __name__ == "__main__":
    print("SA validation started...")

    dirname = os.path.dirname(os.path.abspath(__file__))
    CSV_NAME = "video_duration_by_index.csv"
    RTSP_LIST_NAME = "RTSP_streaming_list_distrib_updated.xml"
    SA_DIR = "v9.1_yolov11l_without_coco_for_new_evalset"
    
    OUTPUT_NAME = "RTSP_SA_result_v1.csv"

    duration_path = os.path.normpath(os.path.join(dirname, "../", CSV_NAME))
    RTSP_list_path = os.path.normpath(os.path.join(dirname, "../", RTSP_LIST_NAME))
    sa_path = os.path.normpath(os.path.join(dirname, "../output/SA/", SA_DIR))
    
    output_path = os.path.normpath(os.path.join(dirname, "../output/pretest/val/", OUTPUT_NAME))

    print(f"✔ CSV_path: {duration_path}")
    print(f"✔ sa_path: {sa_path}")
    print(f"✔ output_path: {output_path}")

    validation_check(duration_path, RTSP_list_path, sa_path, output_path)
