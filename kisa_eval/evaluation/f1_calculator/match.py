def is_match(gt_event, sa_event):
    if gt_event["class"] != sa_event["class"]:
        return False

    gt_time = gt_event["start_time_sec"]
    sa_time = sa_event["start_time_sec"]

    delta = abs(gt_time - sa_time)
    return delta <= 10  # ±10초 허용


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