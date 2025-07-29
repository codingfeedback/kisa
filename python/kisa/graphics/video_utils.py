#video_utils.py
import cv2, sys, time, os, glob, numpy as np
import xml.etree.ElementTree as ET
from PySide6.QtGui  import QImage, QPixmap, QGuiApplication, QKeyEvent, QPainter, QColor, QFont, QTextCursor, QPen, QBrush
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QLineEdit, QDialog, QDialogButtonBox,
                               QHBoxLayout, QLabel, QTextEdit, QPushButton, QFileDialog, QMessageBox)
from utils.utils import ( format_ms, PERSON_CLR, PERSON_IN_A1,
                   FACE_CLR, FONT, FSCALE, FTHICK, LINE_AA, parse_map_file)
from utils.sa_writer import save_sa_xml, save_sa_xml_v2
from graphics.draw_utils import reset_draw_state
from config import VIDEO_DIR, MAP_DIR, VERSION
from base_algo.all_area_algo import AllAreaAlgo


def get_last_dir(self, kind):
    path = self.settings_paths[kind]
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            last_dir = f.read().strip()
            if os.path.isdir(last_dir):
                return last_dir
    return ""


def save_last_dir(self, file_path, kind):
    last_dir = os.path.dirname(file_path)
    path = self.settings_paths[kind]
    with open(path, "w", encoding="utf-8") as f:
        f.write(last_dir)


def find_matching_map_file(video_path, map_dir):
    video_base = os.path.splitext(os.path.basename(video_path))[0]   # C00_005_0001
    video_prefix = video_base.rsplit('_', 1)[0]                     # C00_005

    # 1순위: 지정 폴더(MAP_DIR)
    candidate_names = [
        f"{video_base}.map", f"{video_base}.xml",
        f"{video_prefix}.map", f"{video_prefix}.xml"
    ]
    for cand in candidate_names:
        cand_path = os.path.join(map_dir, cand)
        if os.path.isfile(cand_path):
            return cand_path
    for ext in ["map", "xml"]:
        pattern = os.path.join(map_dir, f"{video_prefix}*.{ext}")
        matches = glob.glob(pattern)
        if matches:
            return matches[0]

    # 2순위: 영상과 같은 폴더
    video_folder = os.path.dirname(video_path)
    for cand in candidate_names:
        cand_path = os.path.join(video_folder, cand)
        if os.path.isfile(cand_path):
            return cand_path
    for ext in ["map", "xml"]:
        pattern = os.path.join(video_folder, f"{video_prefix}*.{ext}")
        matches = glob.glob(pattern)
        if matches:
            return matches[0]

    return None


def open_map_file_by_path(self, file_path):
    save_last_dir(self, file_path, MAP_DIR)
    areas, area_types = parse_map_file(file_path)
    if not areas:
        QMessageBox.warning(self, "오류", f"영역 정보를 읽을 수 없습니다:\n{file_path}")
        return
    self.video_processor.set_areas(areas, area_types, self._alert)
    self.loaded_map_name = os.path.basename(file_path)
    self.loaded_map_path = file_path
    reset_draw_state(self)
    msg = f"{os.path.basename(file_path)}에서 {len(areas)}개 영역 로드됨\n\n" + \
        "\n".join(f"{i+1}. {typ}" for i, typ in enumerate(area_types))
    QMessageBox.information(self, "맵 파일 로드 완료", msg)


# # 📂 버튼
def open_video(self):
    last_dir = get_last_dir(self, VIDEO_DIR)
    file, _ = QFileDialog.getOpenFileName(
        self, "비디오 선택", last_dir, "Videos (*.mp4 *.avi *.mkv *.mov)")
    if file:
        save_last_dir(self, file, VIDEO_DIR)
        map_dir = get_last_dir(self, MAP_DIR)
        found_map = find_matching_map_file(file, map_dir)
        set_zone_rois(self, file)
        open_source(self, file)
        if found_map:
            open_map_file_by_path(self, found_map)
        else:
            print("[INFO] 매칭되는 맵 파일이 없습니다.")

def open_rtsp(self):
    if not getattr(self, "rtsp_files", None):
            QMessageBox.warning(self, "경고",
                                "RTSP 주소 목록이 비어 있습니다.\n먼저 RTSP 리스트를 불러오세요.")
            return
    dlg = QDialog(self)
    dlg.setWindowTitle("RTSP 주소 입력")

    label = QLabel("RTSP 주소를 입력하세요:")
    line_edit = QLineEdit()
    line_edit.setMinimumWidth(400)
    line_edit.setPlaceholderText("rtsp://192.168.0.2:8554/")
    line_edit.setText("rtsp://192.168.0.2:8554/")

    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)

    layout = QVBoxLayout()
    layout.addWidget(label)
    layout.addWidget(line_edit)
    layout.addWidget(buttons)
    dlg.setLayout(layout)

    if dlg.exec():
        url = line_edit.text()
        if not url:
            return
        self.base_rtsp_url = url          # 입력한 주소 보관
        open_source(self, url)
        map_path = self.rtsp_map_files[self.current_rtsp_idx]
        set_zone_rois(self, self.base_rtsp_url, map_path)        # 맵도 적용
        if url in self.rtsp_files:
            self.current_rtsp_idx = self.rtsp_files.index(url)
        else:
            self.current_rtsp_idx = 0      # 또는 None

def next_rtsp_idx(self):
    if self.current_rtsp_idx is None:
        return
    self.current_rtsp_idx += 1
    if self.current_rtsp_idx >= len(self.rtsp_files):
        self.current_rtsp_idx = 0
    return self.current_rtsp_idx


def open_rtsp_list(self):
    last_dir = get_last_dir(self, VIDEO_DIR)
    file_path, _ = QFileDialog.getOpenFileName(
        self, "RTSP 리스트(XML) 열기", last_dir, "XML 파일 (*.xml)"
    )
    if not file_path:
        return
    save_last_dir(self, file_path, VIDEO_DIR)
    self.xml_path = file_path
    tree = ET.parse(self.xml_path)
    root = tree.getroot()

    base_elem = root.find('./Paths/Path')
    base_path = base_elem.text.strip() if base_elem is not None and base_elem.text else ""

    self.rtsp_files = [
        os.path.join(base_path, fn.text.strip())
        for fn in root.findall('./Clips/Video/Clip/FileName')
        if fn.text and fn.text.strip()
    ]
    self.rtsp_map_files = [
        os.path.join(
            get_last_dir(self, MAP_DIR),
            os.path.splitext(os.path.basename(rtsp))[0].rsplit('_', 1)[0] + ".map"
        )
        for rtsp in self.rtsp_files
    ]
    print(f"RTSP LIST: {self.rtsp_files}")
    print(f"RTSP MAP LIST: {self.rtsp_map_files}")

    self.current_rtsp_idx = 0


def set_video_list(self, video_files):
    """동영상 목록 설정"""
    self.video_list = video_files
    self.current_video_idx = 0
    if self.video_list:
        set_zone_rois(self, self.video_list[0])

def set_zone_rois(self, video_path, map_path=None):
    if map_path is None:
        map_path = find_matching_map_file(video_path, get_last_dir(self, MAP_DIR))
        print(f"@@@map_path: {map_path}")
    if map_path and os.path.isfile(map_path):
        # 매칭되는 map파일 불러온 뒤 동영상 재생 및 추론
        areas, types = parse_map_file(map_path)
        self.video_processor.set_areas(areas, types, self._alert)
        self.loaded_map_name = os.path.basename(map_path)
    print(f"Loaded map: {self.loaded_map_name} with {len(areas)} areas.")


def save_events(self):
    if not hasattr(self, "video_src"):
        QMessageBox.warning(self, "경고", "먼저 비디오를 열어 주세요.")
        return
    """SA 파일 저장"""
    print(f"SA 생성 시작... self.video_src={self.video_src}, self.events={self.events}")

    sa_events = []
    event_map = {}  # pid → (start_time, class_name)

    if not self.events:
        print("⚠ 이벤트 없음 → SA 강제 생성")
        sa_events.append({
                "class": "NONE",
                "start_time_sec": 0,
                "duration_sec": 0
            })

    for event in self.events:
        pid = event["pid"]
        etype = event["event_type"]

        if etype in ["INTRUSION", "LOITERING"]:
            cls_name = "Intrusion" if etype == "INTRUSION" else "Loitering"
            event_map[pid] = (event["time"], cls_name)

        elif etype in ["LOITERING_EXIT", "INTRUSION_EXIT"] and pid in event_map:
            start_time, cls_name = event_map.pop(pid)
            duration = event["time"] - start_time
            sa_events.append({
                "class": cls_name,
                "start_time_sec": start_time,
                "duration_sec": duration
            })

    # 종료 이벤트가 없는 pid도 강제 기록
    if event_map:
        print(f"[⚠] 종료 이벤트가 없는 PID 강제 기록: {list(event_map.keys())}")
    for pid, (start_time, cls_name) in event_map.items():
        sa_events.append({
            "class": cls_name,
            "start_time_sec": start_time,
            "duration_sec": 0
        })

    ####### Save results modified by config.py
    output_dir = f"output/SA/{VERSION}"
    os.makedirs(output_dir, exist_ok=True)

    try:
        xml_fname = os.path.basename(self.rtsp_files[self.current_rtsp_idx]).replace(".mp4", "_sa.xml")
    except Exception as e:
        print(f"Error: {e}")
        xml_fname = f"{self.src_name}_sa.xml"
    filename = xml_fname.replace(".mp4", ".xml")

    sa_path = os.path.join(output_dir, xml_fname)
    print(f"######## SA EVNETS={sa_events}")
    save_sa_xml(filename, sa_events, sa_path)
    print(f"✔ SA 생성 완료: {sa_path}")


def save_events_v2(self, event_list):

    print("save_events_v2 실행")

    if not hasattr(self, "video_src"):
        QMessageBox.warning(self, "경고", "먼저 비디오를 열어 주세요.")
        return

    if len(event_list) == 0:
        print("⚠ 이벤트 없음 → SA 강제 생성")
        event_list.append(
                {
                "StartTime" : 0,
                "AlarmDescription" : None,
                "AlarmDuration" : 0,
            }        
        )

    ####### Save results modified by config.py
    output_dir = f"output/SA_v2/{VERSION}"
    os.makedirs(output_dir, exist_ok=True)

    try:
        xml_fname = os.path.basename(self.rtsp_files[self.current_rtsp_idx]).replace(".mp4", "_sa.xml")
    except Exception as e:
        print(f"Error: {e}")
        xml_fname = f"{self.src_name}_sa.xml"
    filename = xml_fname.replace(".mp4", ".xml")

    sa_path = os.path.join(output_dir, xml_fname)

    if event_list[0]['AlarmDescription'] in ["Intrusion", "Loitering", "Falldown"]:
        save_sa_xml_v2(filename, event_list[-1], sa_path)
    else:
        save_sa_xml_v2(filename, event_list, sa_path)

    



def init_times(self):
    self._timer.stop()
    save_events(self)
    save_events_v2(self, AllAreaAlgo.event_list)
    set_zone_rois(self, self.video_src)


def open_map_file(self):
    last_dir = get_last_dir(self, MAP_DIR)
    file, _ = QFileDialog.getOpenFileName(self, "영역정보 파일 열기", last_dir, "Map Files (*.map *.xml)")
    if not file:
        return
    save_last_dir(self, file, MAP_DIR)
    areas, area_types = parse_map_file(file)
    if not areas:
        QMessageBox.warning(self, "오류", f"영역 정보를 읽을 수 없습니다:\n{file}")
        return

    self.video_processor.set_areas(areas, area_types, self._alert)

    self.loaded_map_name = os.path.basename(file)
    self.loaded_map_path = file

    # draw_points **초기화**
    reset_draw_state(self)

    msg = f"{os.path.basename(file)}에서 {len(areas)}개 영역 로드됨\n\n" + \
        "\n".join(f"{i+1}. {typ}" for i, typ in enumerate(area_types))
    QMessageBox.information(self, "맵 파일 로드 완료", msg)


def save_map_file(self):
    # 1. 파일과 드로우 정보 체크
    if not hasattr(self, 'loaded_map_path') or not self.loaded_map_path:
        QMessageBox.warning(self, "경고", "먼저 맵 파일을 열어주세요.")
        return
    if not self.drawn_points or not self.current_area_tag:
        QMessageBox.warning(self, "경고", "먼저 영역을 그리고 [L] 또는 [I] 키로 영역 종류를 지정하세요.")
        return

    # 2. 기존 XML 파싱
    tree = ET.parse(self.loaded_map_path)
    root = tree.getroot()

     # 3. Loitering/Intrusion 태그가 있으면 모두 삭제 (중복방지)
    for tag in ["Loitering", "Intrusion"]:
        for node in root.findall(tag):
            root.remove(node)

    # 4. 새 태그 생성 + 포인트 추가
    new_area = ET.Element(self.current_area_tag)
    for x, y in self.drawn_points:
        ET.SubElement(new_area, "Point").text = f"{x},{y}"

    # 5. <DetectArea> 바로 뒤에 삽입 (없으면 마지막)
    detect_area = root.find('DetectArea')
    if detect_area is not None:
        idx = list(root).index(detect_area)
        root.insert(idx + 1, new_area)
    else:
        root.append(new_area)

    # 6. DetectionAreas 개수 자동 갱신
    num_area = 0
    if root.find("DetectArea") is not None:
        num_area += 1
    if root.find("Loitering") is not None or root.find("Intrusion") is not None:
        num_area += 1
    det_areas_elem = root.find("DetectionAreas")
    if det_areas_elem is not None:
        det_areas_elem.text = str(num_area)

    # 7. 들여쓰기
    def indent(elem, level=0):
        i = "\n" + level * "    "
        if len(elem):
            if not elem.text or not elem.text.strip():
                elem.text = i + "    "
            for child in elem:
                indent(child, level + 1)
            if not elem[-1].tail or not elem[-1].tail.strip():
                elem[-1].tail = i
        if level and (not elem.tail or not elem.tail.strip()):
            elem.tail = "\n" + (level - 1) * "    "
    indent(root)

    # 8. .map 확장자 자동 부여
    save_path, _ = QFileDialog.getSaveFileName(
        self, "맵 파일 저장", self.loaded_map_path, "Map Files (*.map *.xml)")
    if not save_path:
        return
    if not save_path.lower().endswith(".map"):
        save_path += ".map"

    tree.write(save_path, encoding="utf-8", xml_declaration=True)
    QMessageBox.information(self, "완료", f"업데이트된 맵 파일이 저장되었습니다:\n{save_path}")


def open_source(self, path: str):
    if not path:
        return

    self.src_name = os.path.basename(path)

    # RTSP 플래그
    self.is_rtsp = path.startswith("rtsp://")

    print(f"Opening source: {path}")
    # 이전 캡처 해제
    if self.cap and self.cap.isOpened():
        self.cap.release()
    if self.is_rtsp:
        self.cap = cv2.VideoCapture(path, cv2.CAP_FFMPEG)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        print(f"rtsp 연결 안정화 1초 대기..........")
        time.sleep(1.0)  # RTSP 연결 안정화 대기
    else:
        AllAreaAlgo.event_list.clear()
        self.cap = cv2.VideoCapture(path)
    if not self.cap.isOpened():
        self.video_src = None  # 실패 시 명확한 초기화
        return False

    # FPS 동기화
    fps = self.cap.get(cv2.CAP_PROP_FPS)
    self.fps = fps if fps and fps > 1 else 25

    # **상태 초기화**
    self.frame_count = 0
    self.start_time = 0
    self.events = []
    reset_draw_state(self)
    self.drawing_area = False
    self.drawn_points = []
    self.current_area_tag = None

    # 타이머
    if not self._timer.isActive():
        self._timer.start()
    self._timer.start()
    return True


# ────────────────────────────── RTSP helpers ──────────────────────────────
def play_next_rtsp(self):
    """현 스트림 종료(EoF) 시 다음 스트림 순환 재생"""
    print("""현 스트림 종료(EoF) 시 다음 스트림 순환 재생""")
    if not self.rtsp_files or not hasattr(self, "base_rtsp_url"): # 목록이 없거나 RTSP를 아직 입력 안 함
        return

    # next map index
    self.current_rtsp_idx = (self.current_rtsp_idx + 1) % len(self.rtsp_files)
    #  stay rtsp_url
    open_source(self, self.base_rtsp_url)
    # change map
    map_path = self.rtsp_map_files[self.current_rtsp_idx]
    set_zone_rois(self, self.base_rtsp_url, map_path)
