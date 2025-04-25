import os
from evaluation.f1_calculator.gt_parser import parse_gt_file
from evaluation.f1_calculator.sa_parser import parse_sa_file
from evaluation.f1_calculator.match import match_events
from evaluation.f1_calculator.f1_calculator import compute_f1

def main():
    gt_dir = "data/gt"
    sa_dir = "output"

    xml_files = [f for f in os.listdir(gt_dir) if f.endswith(".xml")]

    for f in xml_files:
        gt_path = os.path.join(gt_dir, f)
        sa_path = os.path.join(sa_dir, f)

        if not os.path.exists(sa_path):
            print(f"❌ SA 없음: {f}")
            continue

        gt = parse_gt_file(gt_path)
        sa = parse_sa_file(sa_path)

        result = match_events(gt, sa)
        metrics = compute_f1(result)

        print(f"📄 {f}")
        print(f"TP: {metrics['tp']}, FP: {metrics['fp']}, FN: {metrics['fn']}")
        print(f"Precision: {metrics['precision']:.2f}, Recall: {metrics['recall']:.2f}, F1: {metrics['f1_score']:.2f}")
        print("-" * 40)

if __name__ == "__main__":
    main()