import cv2

# url = "rtsp://admin:admin%233333@172.30.1.102:554/"
# url = "rtsp://admin:admin%233333@172.30.1.102:554/?rtsp_transport=tcp"
url = "rtsp://admin:admin%233333@172.30.1.102:554/Streaming/Channels/102"
# url = "rtsp://172.30.1.102:8080/media/1/2"
cap = cv2.VideoCapture(url)

if not cap.isOpened():
    print("Failed to open RTSP stream")
    exit()
frame_count = 0
while True:
    ret, frame = cap.read()

    frame = cv2.resize(frame, (1536, 864))

    if not ret:
        print("Failed to read frame")
        break

    cv2.imshow("RTSP Stream", frame)
    if cv2.waitKey(1) == 27:  # ESC key
        break

cap.release()
cv2.destroyAllWindows()