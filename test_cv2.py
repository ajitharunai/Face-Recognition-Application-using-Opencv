import cv2
try:
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    print("SUCCESS: cv2.face available")
except Exception as e:
    print(f"FAILURE: {e}")
