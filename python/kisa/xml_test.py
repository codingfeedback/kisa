# from utils.sa_writer import save_sa_xml

# # 테스트 데이터
# filename = "test_video.mp4"
# events = [
#     {"class": "Loitering", "start_time_sec": 83, "duration_sec": 45},
#     {"class": "Intrusion", "start_time_sec": 120, "duration_sec": 10}
# ]

# # 저장 경로
# output_path = "xml_save_folder/test.xml"

# # XML 파일 저장
# save_sa_xml(filename, events, output_path)

import os

base_name = "asdad"
sa_path = "xml_save_folder/" + base_name + ".xml"
print(sa_path)