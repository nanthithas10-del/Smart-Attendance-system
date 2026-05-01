import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

import cv2
import face_recognition
import numpy as np
from datetime import datetime, date, timedelta
import mysql.connector
from deepface import DeepFace
import mediapipe as mp
from scipy.spatial import distance
import random
import tkinter as tk
from threading import Thread

# ================= CONFIG =================
KNOWN_FACES_DIR = r"E:\PythonProject\web_app\static\photo"
RESUME_FOLDER = r"E:\PythonProject\web_app\static\resume"
today = date.today()
EXIT_GAP_SECONDS = 5

# ================= GLOBAL =================
current_name = None

# ================= BLINK CONFIG =================
EAR_THRESHOLD = 0.23
BLINK_FRAMES = 2

LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]

# ================= FUNCTIONS =================
def eye_aspect_ratio(eye_points, landmarks, w, h):
    coords = [(int(landmarks[p].x * w), int(landmarks[p].y * h)) for p in eye_points]
    A = distance.euclidean(coords[1], coords[5])
    B = distance.euclidean(coords[2], coords[4])
    C = distance.euclidean(coords[0], coords[3])
    return (A + B) / (2.0 * C)

def calculate_work_hours(entry_time, exit_time):
    dt1 = datetime.combine(today, entry_time)
    dt2 = datetime.combine(today, exit_time)
    return str((dt2 - dt1)).split(".")[0]

# ================= LOAD FACES =================
known_encodings = []
known_names = []

for file in os.listdir(KNOWN_FACES_DIR):
    if file.lower().endswith((".jpg", ".png")):
        path = os.path.join(KNOWN_FACES_DIR, file)
        image = face_recognition.load_image_file(path)
        enc = face_recognition.face_encodings(image)
        if enc:
            known_encodings.append(enc[0])
            known_names.append(os.path.splitext(file)[0])

# ================= MYSQL =================
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="nandhu02##",
    database="face_attendance"
)
cursor = db.cursor()

# ================= RESUME FUNCTION =================
def open_resume():
    global current_name

    if not current_name or current_name == "Unknown":
        print("❌ No recognized face")
        return

    for file in os.listdir(RESUME_FOLDER):
        if file.lower().startswith(current_name.lower()):
            os.startfile(os.path.join(RESUME_FOLDER, file))
            print("📄 Resume opened")
            return

    print("❌ Resume not found")

# ================= TKINTER =================
root = tk.Tk()
root.title("Face Attendance")
root.geometry("300x200")

# ================= CAMERA FUNCTION =================
def start_camera():
    global current_name

    blink_counter = 0
    blink_detected = False

    cam = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    if not cam.isOpened():
        print("❌ Camera not working")
        return

    mp_face_mesh = mp.solutions.face_mesh
    face_mesh = mp_face_mesh.FaceMesh(refine_landmarks=True)

    while True:
        ret, frame = cam.read()
        if not ret:
            break

        h, w, _ = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # ===== BLINK DETECTION =====
        results = face_mesh.process(rgb)
        if results.multi_face_landmarks:
            for face_landmarks in results.multi_face_landmarks:
                left_ear = eye_aspect_ratio(LEFT_EYE, face_landmarks.landmark, w, h)
                right_ear = eye_aspect_ratio(RIGHT_EYE, face_landmarks.landmark, w, h)
                ear = (left_ear + right_ear) / 2.0

                if ear < EAR_THRESHOLD:
                    blink_counter += 1
                else:
                    if blink_counter >= BLINK_FRAMES:
                        blink_detected = True
                        print("👁 Blink Detected")
                    blink_counter = 0

        locations = face_recognition.face_locations(rgb)
        encodings = face_recognition.face_encodings(rgb, locations)

        for encoding, (top, right, bottom, left) in zip(encodings, locations):

            name = "Unknown"
            emotion = "neutral"
            temperature = round(random.uniform(36.0, 37.5), 1)

            if known_encodings:
                distances = face_recognition.face_distance(known_encodings, encoding)
                best_match = np.argmin(distances)
                if distances[best_match] < 0.6:
                    name = known_names[best_match]

            current_name = name  # ✅ important for resume

            # ===== EMOTION =====
            face_crop = frame[top:bottom, left:right]
            if face_crop.shape[0] > 20 and face_crop.shape[1] > 20:
                try:
                    result = DeepFace.analyze(
                        face_crop,
                        actions=["emotion"],
                        enforce_detection=False,
                        silent=True
                    )
                    emotion = result[0]["dominant_emotion"]
                except:
                    pass

            # ===== DATABASE =====
            if name in known_names:

                cursor.execute("""
                    SELECT id, entry_time, exit_time
                    FROM attendance
                    WHERE name=%s AND date=%s
                    ORDER BY id DESC LIMIT 1
                """, (name, today))

                record = cursor.fetchone()
                now = datetime.now()

                # ENTRY
                if record is None:
                    cursor.execute("""
                        INSERT INTO attendance
                        (name, date, entry_time, entry_emotion, entry_temperature)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (name, today, now.time(), emotion, temperature))
                    db.commit()
                    print(f"✅ {name} ENTRY SAVED")

                # EXIT
                else:
                    attendance_id = record[0]
                    entry_time = record[1]

                    if isinstance(entry_time, timedelta):
                        entry_time = (datetime.min + entry_time).time()

                    entry_datetime = datetime.combine(today, entry_time)
                    gap = (now - entry_datetime).total_seconds()

                    if record[2] is None and gap >= EXIT_GAP_SECONDS:
                        work_hours = calculate_work_hours(entry_time, now.time())

                        cursor.execute("""
                            UPDATE attendance
                            SET exit_time=%s,
                                exit_emotion=%s,
                                exit_temperature=%s,
                                working_hours=%s
                            WHERE id=%s
                        """, (
                            now.time(),
                            emotion,
                            temperature,
                            work_hours,
                            attendance_id
                        ))
                        db.commit()
                        print(f"✅ {name} EXIT UPDATED")

            # ===== DRAW =====
            cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
            cv2.putText(frame, f"{name} | {emotion} | {temperature}C",
                        (left, top - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        cv2.imshow("Face Attendance", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cam.release()
    cv2.destroyAllWindows()

# ===== BUTTONS =====
start_btn = tk.Button(root, text="Start Camera",
                      command=lambda: Thread(target=start_camera, daemon=True).start())
start_btn.pack(pady=10)

resume_btn = tk.Button(root, text="Open Resume", command=open_resume)
resume_btn.pack(pady=10)

root.mainloop()