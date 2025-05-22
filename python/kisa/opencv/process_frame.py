import cv2
import numpy as np

def preprocess_frame(frame):
    """
    프레임 전처리 - 노이즈 제거 및 대비 향상

    Parameters:
    - frame: 입력 프레임
    
    Returns:
    - processed_frame: 전처리된 프레임
    """
    # 1. 가우시안 블러로 노이즈 감소
    blurred = cv2.GaussianBlur(frame, (5, 5), 0)
    
    # 2. CLAHE (Contrast Limited Adaptive Histogram Equalization) 적용
    lab = cv2.cvtColor(blurred, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    cl = clahe.apply(l)
    enhanced = cv2.merge((cl, a, b))
    enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
    
    # 3. bilateral 필터로 엣지 보존하면서 노이즈 제거
    # filtered = cv2.bilateralFilter(enhanced, 9, 75, 75)
    
    return enhanced

# def agcwd(image, w=0.5):
#     is_colorful = len(image.shape) >= 3
#     img = extract_value_channel(image) if is_colorful else image
#     img_pdf = get_pdf(img)
#     max_intensity = np.max(img_pdf)
#     min_intensity = np.min(img_pdf)
#     w_img_pdf = max_intensity * (((img_pdf - min_intensity) / (max_intensity - min_intensity)) ** w)
#     w_img_cdf = np.cumsum(w_img_pdf) / np.sum(w_img_pdf)
#     l_intensity = np.arange(0, 256)
#     l_intensity = np.array([255 * (e / 255) ** (1 - w_img_cdf[e]) for e in l_intensity], dtype=np.uint8)
#     enhanced_image = np.copy(img)
#     height, width = img.shape
#     for i in range(0, height):
#         for j in range(0, width):
#             intensity = enhanced_image[i, j]
#             enhanced_image[i, j] = l_intensity[intensity]
#     enhanced_image = set_value_channel(image, enhanced_image) if is_colorful else enhanced_image
#     return enhanced_image


# def extract_value_channel(color_image):
#     color_image = color_image.astype(np.float32) / 255.
#     hsv = cv2.cvtColor(color_image, cv2.COLOR_BGR2HSV)
#     v = hsv[:, :, 2]
#     return np.uint8(v * 255)


# def get_pdf(gray_image):
#     height, width = gray_image.shape
#     pixel_count = height * width
#     hist = cv2.calcHist([gray_image], [0], None, [256], [0, 256])
#     return hist / pixel_count


# def set_value_channel(color_image, value_channel):
#     value_channel = value_channel.astype(np.float32) / 255
#     color_image = color_image.astype(np.float32) / 255.
#     color_image = cv2.cvtColor(color_image, cv2.COLOR_BGR2HSV)
#     color_image[:, :, 2] = value_channel
#     color_image = np.array(cv2.cvtColor(color_image, cv2.COLOR_HSV2BGR) * 255, dtype=np.uint8)
#     return color_image
