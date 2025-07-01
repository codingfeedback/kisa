import os
import xml.etree.ElementTree as ET

def update_filename_in_xml(directory):
    xml_files = [f for f in os.listdir(directory) if f.endswith("_sa.xml")]

    for filename in xml_files:
        xml_path = os.path.join(directory, filename)
        mp4_name = filename.replace("_sa.xml", ".mp4")

        try:
            tree = ET.parse(xml_path)
            root = tree.getroot()

            # <Filename> 태그 찾기
            filename_element = root.find(".//Header/Filename")
            if filename_element is not None:
                old_value = filename_element.text
                filename_element.text = mp4_name
                tree.write(xml_path, encoding="utf-8", xml_declaration=True)
                print(f"✅ 변경 완료: {filename} → {mp4_name}")
            else:
                print(f"❌ <Filename> 태그 없음: {filename}")
        except Exception as e:
            print(f"❌ 오류 발생: {filename} - {e}")

if __name__ == "__main__":
    target_dir = r"D:\Git_repo\projects\finetree_cv2_aicam\python\kisa\output\pretest\v2"  # 🔁 여기에 대상 폴더 경로를 입력
    update_filename_in_xml(target_dir)
