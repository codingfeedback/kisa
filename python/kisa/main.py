# main.py ── 엔트리 포인트
import argparse, sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication
# from graphics.ui import MainWindow
from graphics.ui import MainWindow

RTSP_URL = "rtsp://admin:admin%233333@192.168.1.1:554/Streaming/Channels/102"

def main():
    parser = argparse.ArgumentParser()
    g = parser.add_mutually_exclusive_group()
    g.add_argument("--camera", action="store_true", help="RTSP_real-time_streaming")
    g.add_argument("--video", type=str, help="video_file_path")
    ##
    g.add_argument("--folder", type=str, help="folder_path_containing_videos")  # 폴더 경로 추가
    ## 
    parser.add_argument("--device", default="cuda", help="cuda | cpu")
    args = parser.parse_args()
    
    src = RTSP_URL if args.camera else args.video

    app = QApplication(sys.argv)
    win = MainWindow(src, args.device); 
    
    if args.folder:
        src = args.folder
        print(f"폴더 경로: {src}")
        # 폴더 내 모든 비디오 파일 경로 추출
        video_files = [os.path.join(src, f) for f in os.listdir(src) if f.endswith(('.mp4', '.avi', '.mov', '.mkv'))]
        print(f"폴더 내 비디오 파일: {video_files}")
        win.set_video_list(video_files)
        
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()