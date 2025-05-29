import cv2, sys, time, os, numpy as np
import xml.etree.ElementTree as ET
from utils.utils import ( format_ms, PERSON_CLR, PERSON_IN_A1,
                   FACE_CLR, FONT, FSCALE, FTHICK, LINE_AA, parse_map_file)


def boxed_text(FONT, FSCALE, FTHICK, LINE_AA, f, text, tl, br, clr):
    lines = text.split("\n")
    pad = 4
    sizes = [cv2.getTextSize(l, FONT, FSCALE, FTHICK)[0] for l in lines]
    w = max(s[0] for s in sizes)
    h_line = sizes[0][1]
    total_h = len(lines) * h_line + int(h_line * 0.2) * (len(lines) - 1)
    x1, y1 = tl
    x2, y2 = br
    ty = y1 - total_h - 2 * pad if y1 - total_h - 2 * pad > 0 else y2 + pad
    cv2.rectangle(f, (x1, ty - pad), (x1 + w + 2 * pad, ty + total_h + pad), clr, -1, LINE_AA)
    for i, l in enumerate(lines):
        y = ty + i * (h_line + int(h_line * 0.2)) + h_line
        cv2.putText(f, l, (x1 + pad, y), FONT, FSCALE, (0, 0, 0), FTHICK + 1, LINE_AA)

def draw_person(self, f, box):
        if box["track_id"] is None:
            return
        pid = int(box["track_id"])
        box_confidence = float(box["confidence"])

        # --- 메인 트래커가 없으면 종료 ---
        main_trk = self.tracks[0] if self.tracks else None
        if not main_trk:
            # print("if not main_trk:")
            return

        # --- id_map 동기화 ---
        # if pid not in main_trk.id_map:
        #     main_trk.id_map[pid] = len(main_trk.id_map) + 1
        # disp_id = main_trk.id_map[pid]

        x1, y1, x2, y2 = map(int, (box["bbox"]))
        cx, cy = (x1 + x2) // 2, y2
        
        in_area = (
        hasattr(main_trk, "area") and
        main_trk.area is not None and
        main_trk.area.shape[0] >= 3 and
        cv2.pointPolygonTest(main_trk.area, (cx, cy), False) >= 0
        )
        clr     = PERSON_IN_A1 if in_area else PERSON_CLR
        

        # ── 일반 바운딩 박스 ────────────────
        cv2.rectangle(f, (x1, y1), (x2, y2), clr, 2)  

        
        # ── 체류 시간 텍스트(원하면 유지) ─────────────
        if hasattr(main_trk, "times") and pid in main_trk.times:
            rec = main_trk.times[pid]
            now = time.time()
            a1 = rec.get("a1_acc", 0.0) + (now - rec["a1_ent"] if rec.get("a1_ent") else 0)
            a2 = rec.get("a2_acc", 0.0) + (now - rec["a2_ent"] if rec.get("a2_ent") else 0)
            lbl = f"P{pid}\nA1:{format_ms(a1)}s\nA2:{format_ms(a2)}s"
            self._boxed_text(f, lbl, (x1, y1), (x2, y2), clr)
        else:
            cv2.putText(f, f"P{pid}", (x1, y1 - 10),
                        FONT, 0.8, clr, 2, LINE_AA)
            cv2.putText(f, f"{box_confidence}", (x1 + 35, y1 - 10),
                        FONT, 0.5, clr, 1, LINE_AA)



def draw_face(f, b):
    x1, y1, x2, y2 = map(int, b.xyxy.cpu().numpy()[0])
    cv2.rectangle(f, (x1, y1), (x2, y2), FACE_CLR, 2, LINE_AA)