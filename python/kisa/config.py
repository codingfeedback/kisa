# config.py

# Debug config
DEBUG_MODE = False # 디버그 모드

# Algo config
LOITER_THRESHOLD = 10.0 # 10초 이상 체류 → 배회

# IOU thresholds
IOU_MATCH_THERSHOLD = 0.95 # 일반) 겹칠 경우 알람 적용
EXCEPT_IOU_MATCH_THERSHOLD = 0.9 # 예외) 겹칠 경우 알람 적용
OUT_MATCH_THRESHOLD = 0.05 # 마케팅 큐 영역에서 적용

# Exception config
EXCEPT_FRAME_COUNT = 19 # 예외 프레임 수 이상일 경우 예외 상황 판단

# Time config
SA_TIME_OFFSET = 1 # SA 이벤트 타임스탬프 지연 시간 (초 단위) 1s->2s 변경

FALL_RATIO_THRESHOLD = 0.9

# Graphics config
VIDEO_DIR = "video"
MAP_DIR = "map"
VERSION = "v2_switch"




