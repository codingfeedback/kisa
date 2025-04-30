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
                # 기존: event_map[pid] = event["time"]
                # 수정: intrusion_active 등 영역 단위로 관리 필요
                event_map["active"] = event["time"]
                event_map["type"] = event["event_type"]
            elif event["event_type"] == "LOITERING_EXIT" and "active" in event_map:
                start_time = event_map["active"]
                duration = event["time"] - start_time
                sa_events.append({
                    "class": "Loitering",
                    "start_time_sec": start_time,
                    "duration_sec": duration
                })
                event_map.clear()
            elif event["event_type"] == "INTRUSION_EXIT" and "active" in event_map:
                start_time = event_map["active"]
                duration = event["time"] - start_time
                sa_events.append({
                    "class": "Intrusion",
                    "start_time_sec": start_time,
                    "duration_sec": duration
                })
                event_map.clear()
                
        # ★ 추가: 종료되지 않은 이벤트(이탈 누락) 처리
        if "active" in event_map:
            start_time = event_map["active"]
            sa_events.append({
                "class": "Intrusion" if event_map["type"] == "INTRUSION" else "Loitering",
                "start_time_sec": start_time,
                "duration_sec": 0  # 종료시간 누락 → 0초로 기록
            })
            event_map.clear()
        print(sa_events)
        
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