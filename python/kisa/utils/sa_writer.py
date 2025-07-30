from lxml import etree
from .time_utils import seconds_to_time

# def save_sa_xml(filename, events, output_path):
#     """
#     filename: 원본 영상 파일명 (ex. "C00_001_0001.mp4")
#     events: list of dict → {"class", "start_time_sec", "duration_sec"}
#     output_path: 저장 경로
#     """

#     print(output_path)
    
#     root = etree.Element("KisaLibraryIndex")
#     library = etree.SubElement(root, "Library")
#     clip = etree.SubElement(library, "Clip")

#     header = etree.SubElement(clip, "Header")
#     etree.SubElement(header, "AlarmEvents").text = str(len(events))
#     etree.SubElement(header, "Filename").text = filename

#     alarms = etree.SubElement(clip, "Alarms")

#     for event in events:
#         alarm = etree.SubElement(alarms, "Alarm")
#         etree.SubElement(alarm, "StartTime").text = seconds_to_time(event["start_time_sec"])
#         etree.SubElement(alarm, "AlarmDescription").text = event["class"].capitalize()
#         etree.SubElement(alarm, "AlarmDuration").text = seconds_to_time(event["duration_sec"])

#     tree = etree.ElementTree(root)
#     tree.write(output_path, encoding="utf-8", pretty_print=True, xml_declaration=True)



def save_sa_xml(filename, events, output_path):
    """
    filename: 원본 영상 파일명 (ex. "C00_001_0001.mp4")
    events: list of dict → {"class", "start_time_sec", "duration_sec"}
    output_path: 저장 경로
    """

    not_marketing = len(events) == 1
    keys_to_check = ["Ingress", "Outgress", "InCount", "OutCount"]

    root = etree.Element("KisaLibraryIndex")
    library = etree.SubElement(root, "Library")
    clip = etree.SubElement(library, "Clip") 

    header = etree.SubElement(clip, "Header")
    etree.SubElement(header, "AlarmEvents").text = str(len(events))
    etree.SubElement(header, "Filename").text = filename

    alarms = etree.SubElement(clip, "Alarms")

    for event in events:
        alarm = etree.SubElement(alarms, "Alarm")
        etree.SubElement(alarm, "StartTime").text = seconds_to_time(event["StartTime"])
        etree.SubElement(alarm, "AlarmDescription").text = event["AlarmDescription"]
        if not_marketing:
            etree.SubElement(alarm, "AlarmDuration").text = seconds_to_time(event["AlarmDuration"])
        else:
            key_found = None
            for k in keys_to_check:
                if k in event:
                    key_found = k
                    break
            if key_found is not None:
                etree.SubElement(alarm, key_found).text = str(event[key_found])
        
    tree = etree.ElementTree(root)
    tree.write(output_path, encoding="utf-8", pretty_print=True, xml_declaration=True)