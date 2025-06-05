import csv
import xml.etree.ElementTree as ET



def update_xml(xml_path, info):
    tree = ET.parse(xml_path)
    root = tree.getroot()

    # 1. Update <Scenario>
    scenario_elem = root.find('.//Scenario')
    if scenario_elem is not None:
        scenario_elem.text = info['Scenario']

    # 2. Add new area tag (e.g., <intrusion>) under <Header>
    header = root.find('.//Header')
    if header is not None:
        # Remove old area tag if already exists
        for old in header.findall(info['Scenario'].capitalize()):
            header.remove(old)
        # Add new area tag
        area_elem = ET.SubElement(header, info['Scenario'].capitalize())
        for pt in info['senario_points'].split(';'):
            ET.SubElement(area_elem, 'Point').text = pt.strip()

    # 3. Update <AlarmDescription> and <StartTime>
    alarm_elem = root.find('.//Alarms/Alarm')
    if alarm_elem is not None:
        alarm_desc = alarm_elem.find('AlarmDescription')
        if alarm_desc is not None:
            alarm_desc.text = info['AlarmDescription']
        start_time = alarm_elem.find('StartTime')
        if start_time is not None:
            start_time.text = info['StartTime']
        alarm_duration = alarm_elem.find('AlarmDuration')
        if alarm_duration is not None and 'AlarmDuration' in info:
            alarm_duration.text = info['AlarmDuration']

    return tree



if __name__ == "__main__":
    print("XML files updated successfully.")
    # You can add more logic here if needed, e.g., logging or further processing
    
    CSV_file = r'D:\004_dataset\02_video\04_KISA\distribution\xml_form_for_gt_v1.csv'
    # Read CSV and update XMLs
    with open(CSV_file, newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            tree = update_xml(row['filepath'], row)
            outname = row['filepath'].replace('.xml', f"_{row['Scenario']}.xml")
            tree.write(outname, encoding='utf-8', xml_declaration=True)