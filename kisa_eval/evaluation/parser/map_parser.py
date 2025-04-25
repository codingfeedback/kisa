from lxml import etree
from shapely.geometry import Polygon

def load_loitering_zone(map_path):
    tree = etree.parse(map_path)
    root = tree.getroot()

    points = root.findall(".//Loitering/Point")
    coords = []
    for pt in points:
        x, y = map(int, pt.text.split(","))
        coords.append((x, y))

    return Polygon(coords)  # shapely polygon