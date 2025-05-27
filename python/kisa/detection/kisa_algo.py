# tracker.py ── 개선된 버전
from collections import defaultdict
import time, cv2, numpy as np
from utils.utils import calculate_intersection_ratio, determine_bbox_movement_with_crossing, except_situation_func

class KISA_ALGO:
    def __init__(self, alert_cb, area_poly, area_type, parent_start_time):
        self.start_time = parent_start_time
        self.hist = defaultdict(list)
        self.times = {}
        self.alert_cb = alert_cb
        self.alert = alert_cb
        self.area = area_poly
        self.area_type = area_type
        self.last_boxes = []
        self.loitering_active = False
        self.prev_bboxes = {}
        self.state = defaultdict(lambda: {
            "inside": False,
            "enter_t": None,
            "is_line_cross_from_outside": False,
            "intrusion_sent": False,
            "loiter_sent": False,
            "last_cx": None,
            "last_cy": None,
            "last_seen": None  # 마지막 감지 시간
        })
        
        # 설정값들을 상수로 분리
        self.LOITER_THRESHOLD = 10.0
        self.AREA_THRESHOLD = 0.95
        self.ID_MATCH_DISTANCE = 25
        self.CLEANUP_INTERVAL = 100  # 100프레임마다 정리

    def update(self, yolo_res, frame_idx, fps):
        # fps 유효성 검사
        if fps <= 0:
            print("Warning: Invalid fps value")
            return
            
        now = frame_idx / fps
        self.last_boxes = yolo_res
        
        # 현재 프레임에서 감지된 ID들
        current_pids = set()

        for b in yolo_res:
            try:
                bbox = self._validate_bbox(b['bbox'])
                if bbox is None:
                    continue
                    
                x1, y1, x2, y2 = bbox
                pid = int(b['track_id'])
                current_pids.add(pid)
                
                bbox_polygon = [x1, y1, x2, y2]
                center_cx, center_cy = (x1 + x2) // 2, (y1 + y2) // 2
                
                # 상태 업데이트
                state = self.state[pid]
                state["last_cx"] = center_cx
                state["last_cy"] = center_cy
                state["last_seen"] = now

                # 영역별 처리
                if self.area_type == "Loitering":
                    self._process_loitering(pid, bbox_polygon, now)
                elif self.area_type == "Intrusion":
                    self._process_intrusion(pid, bbox_polygon, now)
                    
            except (ValueError, KeyError, TypeError) as e:
                print(f"Error processing detection: {e}")
                continue

        # 주기적으로 오래된 데이터 정리
        if frame_idx % self.CLEANUP_INTERVAL == 0:
            self._cleanup_old_data(current_pids, now)

    def _validate_bbox(self, bbox):
        """bbox 유효성 검사"""
        try:
            x1, y1, x2, y2 = map(int, bbox)
            if x1 >= x2 or y1 >= y2 or x1 < 0 or y1 < 0:
                return None
            return [x1, y1, x2, y2]
        except (ValueError, TypeError):
            return None

    def _process_loitering(self, pid, bbox_polygon, now):
        """Loitering 영역 처리"""
        try:
            is_area_approach = self._check_area_approach(bbox_polygon)
            flag = self._check_boundary_crossing(pid, bbox_polygon, now)
            
            state = self.state[pid]
            
            # 진입 상태 업데이트
            if state["is_line_cross_from_outside"] and is_area_approach:
                if not state["inside"]:
                    state["inside"] = True
                    state["enter_t"] = now
                    print(f"[{now:.1f}s] ID {pid} entered loitering area.")

            # 현재 사람의 배회 시간 체크 (기존 로직 수정)
            if state["inside"] and state["enter_t"] is not None:
                dwell = now - state["enter_t"]
                if not state.get("loiter_sent", False) and dwell >= self.LOITER_THRESHOLD:
                    self.alert("LOITERING", pid, now)
                    state["loiter_sent"] = True
                    
        except Exception as e:
            print(f"Error in loitering process: {e}")

    def _process_intrusion(self, pid, bbox_polygon, now):
        """Intrusion 영역 처리"""
        try:
            is_area_approach = self._check_area_approach(bbox_polygon)
            flag = self._check_boundary_crossing(pid, bbox_polygon, now)
            
            state = self.state[pid]
            
            # 진입 감지 시 즉시 알람
            if state["is_line_cross_from_outside"] and is_area_approach:
                if not state["inside"]:
                    state["inside"] = True
                    state["enter_t"] = now
                    self.alert("INTRUSION", pid, now)
                    state["intrusion_sent"] = True
                    print(f"[{now:.1f}s] ID {pid} intruded area.")

            # 예외 상황 처리 (개선)
            if (not state["is_line_cross_from_outside"] and 
                not state.get("intrusion_sent", False) and 
                is_area_approach):
                if self._handle_exception_case(pid, bbox_polygon):
                    state["enter_t"] = now
                    self.alert("INTRUSION", pid, now)
                    state["intrusion_sent"] = True
                    
        except Exception as e:
            print(f"Error in intrusion process: {e}")

    def _check_area_approach(self, bbox_polygon):
        """영역 접근 여부 확인"""
        try:
            ratio = calculate_intersection_ratio(bbox_polygon, self.area)
            return self.AREA_THRESHOLD <= ratio <= 1.0
        except Exception:
            return False

    def _check_boundary_crossing(self, pid, bbox_curr, now):
        """경계 교차 확인"""
        bbox_prev = self.prev_bboxes.get(pid)
        flag = None
        
        if bbox_prev is not None:
            try:
                flag = determine_bbox_movement_with_crossing(self.area, bbox_prev, bbox_curr)
                if flag == 'enter':
                    self.state[pid]["is_line_cross_from_outside"] = True
            except Exception as e:
                print(f"Error in boundary crossing check: {e}")
        
        self.prev_bboxes[pid] = bbox_curr
        return flag

    def _handle_exception_case(self, pid, bbox_curr):
        """예외 상황 처리"""
        bbox_prev = self.prev_bboxes.get(pid)
        try:
            return except_situation_func(self.area, bbox_prev, bbox_curr)
        except Exception as e:
            print(f"Error in exception handling: {e}")
            return False

    def _cleanup_old_data(self, current_pids, now, timeout=30.0):
        """오래된 데이터 정리"""
        to_remove = []
        
        for pid in self.state.keys():
            if pid not in current_pids:
                last_seen = self.state[pid].get("last_seen")
                if last_seen is None or (now - last_seen) > timeout:
                    to_remove.append(pid)
        
        for pid in to_remove:
            if pid in self.state:
                del self.state[pid]
            if pid in self.prev_bboxes:
                del self.prev_bboxes[pid]
            
        if to_remove:
            print(f"Cleaned up {len(to_remove)} old IDs: {to_remove}")
