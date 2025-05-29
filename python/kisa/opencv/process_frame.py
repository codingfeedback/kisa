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