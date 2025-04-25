from shapely.geometry import Point, Polygon

def is_inside_zone(bbox, polygon_points):
    """
    bbox: [x1, y1, x2, y2] - 감지된 객체의 바운딩박스
    polygon_points: [(x1, y1), (x2, y2), ...] - ROI polygon 점 리스트

    return: 중심점이 polygon 안에 있으면 True, 아니면 False
    """
    x1, y1, x2, y2 = bbox
    cx = (x1 + x2) / 2
    cy = (y1 + y2) / 2

    point = Point(cx, cy)
    polygon = Polygon(polygon_points)  # ✅ 여기서 shapely Polygon 객체로 변환

    return polygon.contains(point)
