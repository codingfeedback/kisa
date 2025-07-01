import os, sys
import pandas as pd
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


from f1_calculator.f1_calculator import parse_sa_file


def format_time(seconds):
    return '{:02}:{:02}:{:02}'.format(int(seconds // 3600), int((seconds % 3600) // 60), int(seconds % 60))

def main(sa_dir1, sa_dir2, save_path):
    sa_files = [f for f in os.listdir(sa_dir1) if f.endswith("_sa.xml")]
    rows = []
    non_matching_files = []

    for f in sa_files:
        path1 = os.path.join(sa_dir1, f)
        path2 = os.path.join(sa_dir2, f)

        if not os.path.exists(path2):
            print(f"❌ 매칭 실패: {f} 가 {sa_dir2} 에 없음")
            non_matching_files.append(f)
            continue

        events1 = parse_sa_file(path1)
        events2 = parse_sa_file(path2)

        if not events1 or not events2:
            print(f"⚠️ 이벤트 없음: {f}")
            continue

        time1 = events1[0]["start_time_sec"]
        time2 = events2[0]["start_time_sec"]
        diff_raw = time1 - time2
        diff = abs(time1 - time2)

        rows.append({
            "Filename": f.replace("_sa.xml", ""),
            "SA1_StartTime": format_time(time1),
            "SA2_StartTime": format_time(time2),
            "Raw_Diff(sec)": diff_raw,
            "Time_Diff(sec)": diff
        })

    df = pd.DataFrame(rows)
    df = df.sort_values(by="Time_Diff(sec)", ascending=False)

    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    df.to_csv(save_path, index=False)
    print(f"✅ 결과 저장 완료: {save_path}")
    
    print("❗️ 매칭 실패한 파일들:")
    if non_matching_files:
        for file in non_matching_files:
            print(f"  - {file}")

if __name__ == "__main__":
    
    
    
    dirname = os.path.dirname(os.path.abspath(__file__))
    print(f"####dirname: {dirname}")
    SA_DIR_1 = "v1"
    SA_DIR_2 = "v2"
    SAVE_FILE = "test_v1.csv"

    sa_path1 = os.path.normpath(os.path.join(dirname, "../output/pretest", SA_DIR_1))
    sa_path2 = os.path.normpath(os.path.join(dirname, "../output/pretest", SA_DIR_2))
    save_path = os.path.normpath(os.path.join(dirname, "../etc/comparison_SA", SAVE_FILE))

    print(f"SA1 Directory: {sa_path1}")
    print(f"SA2 Directory: {sa_path2}")
    print(f"Save Path: {save_path}")

    main(sa_path1, sa_path2, save_path)
