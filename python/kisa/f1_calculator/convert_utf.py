import os

def convert_xml_to_utf8_overwrite(src_path):
    # Read the first 200 bytes to check the encoding declaration
    with open(src_path, 'rb') as f:
        head = f.read(200).decode(errors='ignore')

    # If not a CP949/EUC-KR file, skip
    if not any(enc in head.lower() for enc in ['cp949', 'euc-kr']):
        print(f"Skip (already UTF-8?): {src_path}")
        return

    # Try reading as cp949
    try:
        with open(src_path, 'r', encoding='cp949') as f:
            content = f.read()
    except UnicodeDecodeError:
        # If it fails, try EUC-KR
        with open(src_path, 'r', encoding='euc-kr') as f:
            content = f.read()

    # Replace encoding declaration
    for old_enc in ['cp949', 'CP949', 'euc-kr', 'EUC-KR']:
        content = content.replace(f'encoding="{old_enc}"', 'encoding="UTF-8"')
        content = content.replace(f"encoding='{old_enc}'", "encoding='UTF-8'")

    # Overwrite as UTF-8
    with open(src_path, 'w', encoding='utf-8') as f:
        f.write(content)

    print(f"Converted (overwritten): {src_path}")

# Usage example for a folder
folder = "../output/GT/dist"
for fname in os.listdir(folder):
    if fname.lower().endswith(".xml"):
        fpath = os.path.join(folder, fname)
        convert_xml_to_utf8_overwrite(fpath)
