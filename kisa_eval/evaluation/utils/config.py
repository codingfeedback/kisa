# 얼마나 오래 머물러야 Loitering으로 간주할지 (초)
LOITERING_REQUIRED_DURATION = 10

# Loitering의 정상 검출 허용 시간 오차 (±초)
LOITERING_TOLERANCE_SEC = 10

# Intrusion의 허용 시간 오차
INTRUSION_TOLERANCE_SEC = 10

# 이벤트 클래스 목록
CLASSES = ["loitering", "intrusion"]

# 평가용 매칭 기준 (IoU나 시간 기반도 확장 가능)
MATCH_METHOD = "time"  # or "iou"