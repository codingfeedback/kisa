import cv2

# url = "rtsp://admin:admin%233333@172.30.1.102:554/"
url = "rtsp://admin:admin%233333@192.168.1.1:554/"
# url = "rtsp://172.30.1.102:8080/media/1/2"
cap = cv2.VideoCapture(url)

if not cap.isOpened():
    print("Failed to open RTSP stream")
    exit()
frame_count = 0
while True:
    ret, frame = cap.read()
    if frame_count % 3 != 0:
        print("Frame count:", frame_count)
        frame_count += 1
        continue
    if not ret:
        print("Failed to read frame")
        break
    # cv2.imshow("RTSP Stream", frame)
    if cv2.waitKey(1) == 27:  # ESC key
        break

cap.release()
cv2.destroyAllWindows()