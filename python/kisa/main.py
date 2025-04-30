# main.py ── 엔트리 포인트
import argparse, sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication
from graphics.ui import MainWindow

RTSP_URL = "rtsp://admin:admin%233333@192.168.1.1:554/Streaming/Channels/102"

def main():
    parser = argparse.ArgumentParser()
    g = parser.add_mutually_exclusive_group()
    g.add_argument("--camera", action="store_true", help="RTSP_real-time_streaming")
    g.add_argument("--video", type=str, help="video_file_path")
    parser.add_argument("--device", default="cuda", help="cuda | cpu")
    args = parser.parse_args()
    
    src = RTSP_URL if args.camera else args.video
    
    app = QApplication(sys.argv)
    win = MainWindow(src, args.device); 
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()