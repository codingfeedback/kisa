import os
import cv2
from evaluation.f1_calculator.gt_parser import load_loitering_roi
from evaluation.utils.roi_checker import is_inside_zone
from evaluation.utils.loitering_timer import LoiteringTracker
from evaluation.sa_writer import save_sa_xml
from evaluation.yolo_detector import detect_persons

def get_sa_output_path(video_path, output_dir="output"):
    base = os.path.splitext(os.path.basename(video_path))[0]
    return os.path.join(output_dir, base + ".xml")

def get_gt_path(video_path, gt_dir="data/gt"):
    base = os.path.splitext(os.path.basename(video_path))[0]
    return os.path.join(gt_dir, base + ".xml")

def process_video(video_path, gt_path, output_dir="output"):
    polygon = load_loitering_roi(gt_path)
    loitering_tracker = LoiteringTracker(required_duration_sec=10)

    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)

    frame_idx = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        current_sec = int(frame_idx / fps)
        detections = detect_persons(frame)

        if frame_idx % int(fps) == 0:
            print(f"[Frame {frame_idx}] ▶ 감지된 사람 수: {len(detections)}")

        for person_id, bbox in detections:
            inside = is_inside_zone(bbox, polygon)
            if frame_idx % int(fps) == 0:
                print(f"  └ id={person_id} inside={inside} bbox={bbox} time={current_sec}s")
            loitering_tracker.update(person_id, inside, current_sec)

        frame_idx += 1

    cap.release()

    events = loitering_tracker.get_events()
    print(f"🎯 최종 이벤트 수: {len(events)}")
    for e in events:
        print(f"📍 SA 기록 → id={e['id']} start={e['start_time_sec']} duration={e['duration_sec']}")
        e["class"] = "loitering"

    if events:
        video_name = os.path.basename(video_path)
        sa_path = get_sa_output_path(video_path, output_dir)
        save_sa_xml(video_name, events, sa_path)
        print(f"✔ SA 생성 완료: {sa_path}")
    else:
        print(f"⚠ 이벤트 없음 → SA 생성 생략: {video_path}")

def main():
    video_dir = "data/videos"
    gt_dir = "data/gt"
    output_dir = "output"
    os.makedirs(output_dir, exist_ok=True)

    video_files = [f for f in os.listdir(video_dir) if f.endswith(".mp4")]

    for vf in video_files:
        video_path = os.path.join(video_dir, vf)
        gt_path = os.path.join(gt_dir, os.path.splitext(vf)[0] + ".xml")

        print(f"💡 영상 파일: {vf}")
        print(f"💡 찾는 GT 파일: {gt_path}")
        print(f"💡 GT 존재 여부: {os.path.exists(gt_path)}")

        if not os.path.exists(gt_path):
            print(f"🔕 GT 없음 → Loitering 패스: {vf}")
            continue

        print(f"▶ Loitering 처리중: {video_path}")
        process_video(video_path, gt_path, output_dir)

if __name__ == "__main__":
    main()