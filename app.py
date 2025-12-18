import streamlit as st
import cv2
import numpy as np
from PIL import Image
import os
import pickle

st.set_page_config(page_title="Face Recognition App (OpenCV)", layout="wide")

st.title("Face Recognition App 📸 (OpenCV)")

# Constants
CASCADE_PATH = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'

# Initialize Session State
if 'face_dict' not in st.session_state:
    st.session_state.face_dict = {} # id -> name
if 'next_id' not in st.session_state:
    st.session_state.next_id = 0
if 'model_trained' not in st.session_state:
    st.session_state.model_trained = False

# We need to persist the model in memory or file. 
# LBPHFaceRecognizer matches internal state to IDs.
# Since Streamlit reruns, we need to be careful. 
# We'll re-train from stored images or keep the model in a global wrapper if possible, 
# but Streamlit reloads modules. 
# Better strategy: Save the model to a file 'trainer.yml' if possible, or just re-train on every run if dataset is small.
# For this demo, let's try to save `trainer.yml` locally.

MODEL_FILE = 'trainer.yml'
LABELS_FILE = 'labels.pickle'

def get_face_detector():
    face_cascade = cv2.CascadeClassifier(CASCADE_PATH)
    return face_cascade

def get_recognizer():
    return cv2.face.LBPHFaceRecognizer_create()

def load_data():
    if os.path.exists(LABELS_FILE) and os.path.exists(MODEL_FILE):
        with open(LABELS_FILE, 'rb') as f:
            st.session_state.face_dict = pickle.load(f)
            # find max id
            if st.session_state.face_dict:
                st.session_state.next_id = max(st.session_state.face_dict.keys()) + 1
            else:
                st.session_state.next_id = 0
        st.session_state.model_trained = True

# Load initial data
# simple check to avoid reloading every time if session state is populated
if not st.session_state.get('loaded', False):
    load_data()
    st.session_state['loaded'] = True

with st.sidebar:
    st.header("1. Register Faces")
    uploaded_ref_img = st.file_uploader("Upload a face to register", type=['jpg', 'jpeg', 'png'], key="register")
    name_input = st.text_input("Enter Name")
    
    if st.button("Add Person"):
        if uploaded_ref_img is not None and name_input:
            try:
                # Load image
                pil_image = Image.open(uploaded_ref_img).convert('L') # Convert to grayscale
                image_np = np.array(pil_image, 'uint8')
                
                # Detect faces
                detector = get_face_detector()
                faces = detector.detectMultiScale(image_np, scaleFactor=1.1, minNeighbors=5)
                
                if len(faces) == 0:
                    st.error("No face detected.")
                elif len(faces) > 1:
                    st.error("Multiple faces detected. Use a single face image.")
                else:
                    (x,y,w,h) = faces[0]
                    roi = image_np[y:y+h, x:x+w]
                    
                    # Prepare data for training
                    # In a real app we'd save the images. 
                    # Here we will just update the model? 
                    # LBPH support update() but we need to load existing model first.
                    
                    recognizer = get_recognizer()
                    if os.path.exists(MODEL_FILE):
                        recognizer.read(MODEL_FILE)
                    
                    current_id = st.session_state.next_id
                    
                    # Update the model
                    # LBPH update takes a list of images and list of labels
                    recognizer.update([roi], np.array([current_id]))
                    
                    # Save results
                    recognizer.write(MODEL_FILE)
                    st.session_state.face_dict[current_id] = name_input
                    st.session_state.next_id += 1
                    st.session_state.model_trained = True
                    
                    with open(LABELS_FILE, 'wb') as f:
                        pickle.dump(st.session_state.face_dict, f)
                        
                    st.success(f"Added {name_input} (ID: {current_id})")
                    
            except Exception as e:
                st.error(f"Error: {e}")
        else:
             st.info("Upload image and enter name.")

    st.divider()
    st.write("Known People:")
    st.write(list(st.session_state.face_dict.values()))

st.header("2. Recognize Faces")
uploaded_unknown_img = st.file_uploader("Check Image", type=['jpg', 'jpeg', 'png'], key="check")

if uploaded_unknown_img is not None:
    if not st.session_state.model_trained:
        st.warning("No faces registered yet. Please register someone first.")
    else:
        try:
            pil_image = Image.open(uploaded_unknown_img).convert('RGB')
            img_np = np.array(pil_image)
            gray = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)
            
            detector = get_face_detector()
            faces = detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)
            
            recognizer = get_recognizer()
            recognizer.read(MODEL_FILE)
            
            for (x,y,w,h) in faces:
                roi_gray = gray[y:y+h, x:x+w]
                id_, confidence = recognizer.predict(roi_gray)
                
                # Confidence: 0 is perfect match. < 100 is usually good match.
                if confidence < 100:
                    name = st.session_state.face_dict.get(id_, "Unknown")
                    conf_str = f"  {round(100 - confidence)}%"
                else:
                    name = "Unknown"
                    conf_str = f"  {round(100 - confidence)}%"

                cv2.rectangle(img_np, (x,y), (x+w,y+h), (0,255,0), 2)
                cv2.putText(img_np, str(name), (x+5,y-5), cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,255), 2)
                
            st.image(img_np, caption="Result")
            if len(faces) == 0:
                st.info("No faces found.")
                
        except Exception as e:
            st.error(f"Error: {e}")

st.divider()

st.header("3. Live Recognition")

# Toggle to start/stop the live loop
run_live = st.checkbox("Run Live Camera", key="run_live")

# Placeholder for the video frame
frame_placeholder = st.empty()

if run_live:
    # Initialize camera
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        st.error("Could not open webcam. Make sure it is connected and not used by another application.")
    else:
        # Load model once if possible
        recognizer = get_recognizer()
        if st.session_state.model_trained and os.path.exists(MODEL_FILE):
             recognizer.read(MODEL_FILE)
        
        detector = get_face_detector()
        
        st.write("Press the checkbox again to stop.")
        
        while run_live:
            ret, frame = cap.read()
            if not ret:
                st.error("Failed to read from webcam.")
                break
            
            # Face Detection
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)
            
            for (x,y,w,h) in faces:
                # Recognition logic
                name = "Unknown"
                if st.session_state.model_trained:
                    roi_gray = gray[y:y+h, x:x+w]
                    try:
                        id_, confidence = recognizer.predict(roi_gray)
                        if confidence < 100:
                            name = st.session_state.face_dict.get(id_, "Unknown")
                            conf_str = f"{round(100 - confidence)}%"
                        else:
                             name = "Unknown"
                    except Exception:
                        pass
                
                # Draw Box
                cv2.rectangle(frame, (x,y), (x+w,y+h), (0,255,0), 2)
                cv2.putText(frame, name, (x+5,y-5), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,255), 2)

            # Convert to RGB for Streamlit
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Update the image
            frame_placeholder.image(frame_rgb, channels="RGB")
            
            # Check if user unchecked the box (Streamlit reruns script on interaction, 
            # but inside this loop we might not catch the UI update immediately unless we break 
            # or rely on Streamlit's execution model which usually kills the script on rerun)
            # However, for a tight loop, we rely on the generic Streamlit stop mechanism.
            
        cap.release()
