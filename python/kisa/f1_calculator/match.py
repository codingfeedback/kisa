def is_match(gt_event, sa_event):
    if gt_event["class"] != sa_event["class"]:
        return False

    gt_time = gt_event["start_time_sec"]
    sa_time = sa_event["start_time_sec"]

    # ✅ 수정: GT 시작 시간 -2초 ~ +10초 사이에 SA가 들어와야 정상
    lower_bound = gt_time - 2
    upper_bound = gt_time + 10

    return lower_bound <= sa_time <= upper_bound


def match_events(gt_events, sa_events):
    matched = []
    unmatched_gt = gt_events[:]
    unmatched_sa = sa_events[:]

    for gt in gt_events:
        for sa in sa_events:
            if is_match(gt, sa):
                matched.append((gt, sa))
                unmatched_gt.remove(gt)
                unmatched_sa.remove(sa)
                break

    return {
        "tp": matched,
        "fn": unmatched_gt,
        "fp": unmatched_sa
    }