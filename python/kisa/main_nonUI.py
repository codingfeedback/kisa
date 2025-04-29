# main.py ── 엔트리 포인트
import argparse, sys
import os
from opencv.imshow_my import imshow_with_detection
from utils.sa_writer import save_sa_xml
sys.path.append(os.path.dirname(os.path.abspath(__file__)))


RTSP_URL = "rtsp://admin:admin%233333@192.168.1.1:554/Streaming/Channels/102"

def main():
    parser = argparse.ArgumentParser()
    g = parser.add_mutually_exclusive_group(required=True)
    g.add_argument("--camera", action="store_true")
    g.add_argument("--video", type=str)
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args()
    src = RTSP_URL if args.camera else args.video

    save_sa_folder = "xml_save_folder"
    # xml_save_folder 디렉토리 생성
    os.makedirs(save_sa_folder, exist_ok=True)

    # 이벤트 리스트 받기
    events = imshow_with_detection(src, args.device)

    if events:
        # 이벤트 처리
        sa_events = []
        event_map = {}  # pid별 이벤트 시작 시간 저장
        
        for event in events:
            pid = event["pid"]
            if event["event_type"] in ["INTRUSION", "LOITERING"]:
                event_map[pid] = event["time"]
            elif event["event_type"] == "LOITERING_EXIT" and pid in event_map:
                start_time = event_map[pid]
                duration = event["time"] - start_time
                sa_events.append({
                    "class": "Loitering",
                    "start_time_sec": start_time,
                    "duration_sec": duration
                })
                del event_map[pid]
        
        # SA 파일 저장
        video_name = os.path.basename(src)  # 동영상 파일 이름만 추출
        base_name = os.path.splitext(video_name)[0]  # 확장자 제거
        sa_path = os.path.join("xml_save_folder/" + base_name + ".xml")
        save_sa_xml(src, sa_events, sa_path)
        print(f"✔ SA 생성 완료: {sa_path}")
    else:
        print(f"⚠ 이벤트 없음 → SA 생성 생략")

if __name__ == "__main__":
    main()