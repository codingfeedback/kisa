##evaluate.py
import os, sys
import pandas as pd
from f1_calculator import parse_gt_file, parse_sa_file, compute_f1
from match import match_events
from tabulate import tabulate

def main(gt_dir, sa_dir, save_path):
    xml_files = [f for f in os.listdir(gt_dir) if f.lower().endswith(".xml")]
    rows = []
    TP = FP = FN = 0

    for f in xml_files:
        gt_path = os.path.join(gt_dir, f)
        sa_filename = f.replace('.xml', '_sa.xml')
        sa_path = os.path.join(sa_dir, sa_filename)

        if not os.path.exists(sa_path):
            print(f"❌ SA 없음: {sa_filename}")
            continue

        gt_events = parse_gt_file(gt_path)
        sa_events = parse_sa_file(sa_path)

        # For each GT event, try to match with any SA event (you may want to optimize or improve this logic)
        matched_idx = set()
        for gt_event in gt_events:
            gt_label = gt_event['class']
            gt_time = gt_event['start_time_sec']
            gt_time_str = '{:02}:{:02}:{:02}'.format(gt_time // 3600, (gt_time % 3600) // 60, gt_time % 60)
            gt_direction = gt_event.get('direction', '')
            gt_inout = gt_event.get('inout', '')

            if gt_label in ["PeopleCounting", "Queueing"]:
                if gt_inout in [None, '', 'nan']:
                    continue  # 이 경우만 in/out 필요

            found = False
            matched_sa_time_str = ""
            matched_diff = ""
            matched_inout = ""

            for i, sa_event in enumerate(sa_events):
                if i in matched_idx:
                    continue  # already matched this SA event


                sa_label = sa_event['class']
                sa_time = sa_event['start_time_sec']
                sa_time_str = '{:02}:{:02}:{:02}'.format(sa_time // 3600, (sa_time % 3600) // 60, sa_time % 60)
                sa_direction = sa_event.get('direction', '')
                sa_inout = sa_event.get('inout', '')

                diff = sa_time - gt_time

                if gt_label == sa_label:
                    # 알람 종류에 따라 시간 조건 다르게 적용
                    if gt_label in ["PeopleCounting", "Queueing"]:
                        match_range = 2
                    else:
                        match_range = 10

                # Matching
                if  (gt_time - 2) <= sa_time <= (gt_time + match_range):
                    if gt_label not in ["PeopleCounting", "Queueing"] or gt_direction == sa_direction :
                        if str(gt_inout) == str(sa_inout):  # 문자열로 비교
                            TP += 1
                            matched_idx.add(i)
                            found = True
                            matched_sa_time_str = sa_time_str
                            matched_diff = diff
                            matched_inout = sa_inout
                            break
            if not found:
                FN += 1


            rows.append({
                "Filename": f.lower(),
                "AlarmDescription": gt_label,
                "Direction": gt_direction,
                "In/Out": gt_inout,
                "GT_StartTime": gt_time_str,
                "SA_StartTime": matched_sa_time_str,
                "StartTime_Diff(sec)": matched_diff,
                "Matched": found
            })
        # Any SA events not matched are FP
        for i, sa_event in enumerate(sa_events):
            if i not in matched_idx:
                FP += 1

    # Calculate metrics
    precision = TP / (TP + FP) if (TP + FP) > 0 else 0
    recall = TP / (TP + FN) if (TP + FN) > 0 else 0
    f1_score = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0

    rows.append({
        "Filename": "✅F1-Score Summary",
        "AlarmDescription": f"TP={TP}, FP={FP}, FN={FN}",
        "GT_StartTime": f"Precision={precision:.2f}",
        "SA_StartTime": f"Recall={recall:.2f}",
        "StartTime_Diff(sec)": f"F1={f1_score:.2f}"
    })

    df = pd.DataFrame(rows)

    # 정렬 오류 방지를 위한 정수형 변환
    df["In/Out"] = pd.to_numeric(df["In/Out"], errors="coerce").astype("Int64")

    # 다중 정렬 수행
    df = df.sort_values(
        by=["AlarmDescription","Filename", "In/Out"],
        ascending=[True, True, True],
        na_position="last"
    )

    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    df.to_csv(save_path, index=False)
    print(f"\n✅ Results saved to {save_path}")
    # print(tabulate(df, headers='keys', tablefmt='grid'))

if __name__ == "__main__":
    dirname = os.path.dirname(os.path.abspath(__file__))

    GT_DIR = "marketing_falldown"
    SA_DIR = "v1"
    SAVE_FILE = "250730_v2_test.csv"

    gt_path = os.path.normpath(os.path.join(dirname, "../output/GT", GT_DIR))
    sa_path = os.path.normpath(os.path.join(dirname, "../output/SA_v2", SA_DIR))
    save_path = os.path.normpath(os.path.join(dirname, "../f1_calculator/f1_score", SAVE_FILE))


    print(f"GT Directory: {gt_path}")
    print(f"SA Directory: {sa_path}")
    print(f"Save Path: {save_path}")
    main(gt_path, sa_path, save_path)