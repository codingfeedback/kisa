# tracker.py ── 영역 체류 시간 · IN/OUT 이벤트 관리
import time
from collections import defaultdict
import cv2
from utils.utils import Area_A1, Area_A2, is_inside

MISSING_THRESH, ENTER_THRESH = 30, 6   # 프레임 단위

class ZoneTracker:
    def __init__(self, alert_cb=None):
        self.id_map = {}           # raw → disp
        self.next_disp = 1
        self.hist = defaultdict(list)  # disp → [(x,y,t)]
        self.times = {}            # disp → dict
        self.area1 = {"in":0,"out":0,"now":set()}
        self.area2 = {"in":0,"out":0,"now":set()}
        self.alert_cb = alert_cb   # 콜백(영역명, disp_id)

    # ── 호출: update(ultralytics Results 객체) ──
    def update(self, res):
        boxes=res.boxes
        now=time.time()
        seen=set()

        for b in boxes:
            if b.id is None or int(b.cls)!=0:   # 사람만
                continue
            raw=int(b.id)
            if raw not in self.id_map:
                self.id_map[raw]=self.next_disp
                self.times[self.next_disp]={
                    "a1_acc":0.,"a1_ent":None,"a1_cnt":0,
                    "a2_acc":0.,"a2_ent":None,"a2_cnt":0,
                    "miss":0}
                self.next_disp+=1
            disp=self.id_map[raw]
            rec=self.times[disp]
            x1,y1,x2,y2=map(int,b.xyxy.cpu().numpy()[0])
            cx,cy=x1,y2

            # ── 영역1
            if is_inside(Area_A1,cx,cy):
                rec["a1_cnt"]+=1
                if rec["a1_cnt"]>=ENTER_THRESH and rec["a1_ent"] is None:
                    rec["a1_ent"]=now
                    self.area1["in"]+=1
                    if self.alert_cb: self.alert_cb("Area1",disp)
                    rec["a1_cnt"]=0
            else:
                rec["a1_cnt"]=0
                if rec["a1_ent"] is not None:
                    rec["a1_acc"]+=now-rec["a1_ent"]
                    rec["a1_ent"]=None
                    self.area1["out"]+=1
            # ── 영역2
            if is_inside(Area_A2,cx,cy):
                rec["a2_cnt"]+=1
                if rec["a2_cnt"]>=ENTER_THRESH and rec["a2_ent"] is None:
                    rec["a2_ent"]=now
                    self.area2["in"]+=1
                    if self.alert_cb: self.alert_cb("Area2",disp)
                    rec["a2_cnt"]=0
            else:
                rec["a2_cnt"]=0
                if rec["a2_ent"] is not None:
                    rec["a2_acc"]+=now-rec["a2_ent"]
                    rec["a2_ent"]=None
                    self.area2["out"]+=1

            seen.add(raw); rec["miss"]=0

        # ── 미검출 grace 처리
        for raw,disp in self.id_map.items():
            if raw in seen: continue
            rec=self.times[disp]; rec["miss"]+=1
            if rec["miss"]<MISSING_THRESH: continue
            if rec["a1_ent"] is not None:
                rec["a1_acc"]+=now-rec["a1_ent"]; rec["a1_ent"]=None; self.area1["out"]+=1
            if rec["a2_ent"] is not None:
                rec["a2_acc"]+=now-rec["a2_ent"]; rec["a2_ent"]=None; self.area2["out"]+=1
            rec["miss"]=0  # 1회만 집계

        # ── 현재 영역 안 인원 집계
        self.area1["now"].clear(); self.area2["now"].clear()
        for disp,rec in self.times.items():
            if rec["a1_ent"] : self.area1["now"].add(disp)
            if rec["a2_ent"] : self.area2["now"].add(disp)