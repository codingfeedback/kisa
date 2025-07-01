import os, sys
import pandas as pd
from f1_calculator import parse_gt_file, parse_sa_file, compute_f1
from match import match_events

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
            found = False

            for i, sa_event in enumerate(sa_events):
                if i in matched_idx:
                    continue  # already matched this SA event

                sa_label = sa_event['class']
                sa_time = sa_event['start_time_sec']
                sa_time_str = '{:02}:{:02}:{:02}'.format(sa_time // 3600, (sa_time % 3600) // 60, sa_time % 60)
                diff = sa_time - gt_time

                # Matching: same label and GT -2 <= SA <= GT +10
                if gt_label == sa_label and (gt_time - 2) <= sa_time <= (gt_time + 10):
                    TP += 1
                    matched_idx.add(i)
                    found = True
                    rows.append({
                        "Filename": f.lower(),
                        "AlarmDescription": gt_label,
                        "GT_StartTime": gt_time_str,
                        "SA_StartTime": sa_time_str,
                        "StartTime_Diff(sec)": diff
                    })
                    break

            if not found:
                FN += 1
                rows.append({
                    "Filename": f.lower(),
                    "AlarmDescription": gt_label,
                    "GT_StartTime": gt_time_str,
                    "SA_StartTime": "",
                    "StartTime_Diff(sec)": ""
                })

        # Any SA events not matched are FP
        for i, sa_event in enumerate(sa_events):
            if i not in matched_idx:
                FP += 1
                sa_label = sa_event['class']
                sa_time = sa_event['start_time_sec']
                sa_time_str = '{:02}:{:02}:{:02}'.format(sa_time // 3600, (sa_time % 3600) // 60, sa_time % 60)
                rows.append({
                    "Filename": f.lower(),
                    "AlarmDescription": sa_label,
                    "GT_StartTime": "",
                    "SA_StartTime": sa_time_str,
                    "StartTime_Diff(sec)": ""
                })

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
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    df.to_csv(save_path, index=False)
    print(f"\n✅ Results saved to {save_path}")

if __name__ == "__main__":
    dirname = os.path.dirname(os.path.abspath(__file__))
    
    GT_DIR = "dist"
    SA_DIR = "v14_finetuned_without_coco_album"
    SAVE_FILE = "test___________.csv"
    
    gt_path = os.path.normpath(os.path.join(dirname, "../output/GT", GT_DIR))
    sa_path = os.path.normpath(os.path.join(dirname, "../output/SA", SA_DIR))
    save_path = os.path.normpath(os.path.join(dirname, "../f1_calculator/f1_score", SAVE_FILE))
    
    
    print(f"GT Directory: {gt_path}")
    print(f"SA Directory: {sa_path}")
    print(f"Save Path: {save_path}")
    main(gt_path, sa_path, save_path)