mysql -u root -p

(Enter your MySQL password)









 USE face\_attendance;



DROP TABLE IF EXISTS attendance;

CREATE TABLE attendance (

id INT AUTO\_INCREMENT PRIMARY KEY,

name VARCHAR(100),

date DATE,

entry\_time TIME,

exit\_time TIME,

entry\_emotion VARCHAR(50),

exit\_emotion VARCHAR(50),

entry\_temperature FLOAT,

exit\_temperature FLOAT,

working\_hours VARCHAR(20));





SELECT\*FROM attendance;









import os

os.environ\['TF\_CPP\_MIN\_LOG\_LEVEL'] = '3'



import cv2

import face\_recognition

import numpy as np

from datetime import datetime, date, timedelta

import mysql.connector

from deepface import DeepFace

import mediapipe as mp

from scipy.spatial import distance

import random

import tkinter as tk

from threading import Thread



\# ================= CONFIG =================

KNOWN\_FACES\_DIR = r"E:\\PythonProject\\web\_app\\static\\photo"

RESUME\_FOLDER = r"E:\\PythonProject\\web\_app\\static\\resume"

today = date.today()

EXIT\_GAP\_SECONDS = 5



\# ================= GLOBAL =================

current\_name = None



\# ================= BLINK CONFIG =================

EAR\_THRESHOLD = 0.23

BLINK\_FRAMES = 2



LEFT\_EYE = \[33, 160, 158, 133, 153, 144]

RIGHT\_EYE = \[362, 385, 387, 263, 373, 380]



\# ================= FUNCTIONS =================

def eye\_aspect\_ratio(eye\_points, landmarks, w, h):

&#x20;   coords = \[(int(landmarks\[p].x \* w), int(landmarks\[p].y \* h)) for p in eye\_points]

&#x20;   A = distance.euclidean(coords\[1], coords\[5])

&#x20;   B = distance.euclidean(coords\[2], coords\[4])

&#x20;   C = distance.euclidean(coords\[0], coords\[3])

&#x20;   return (A + B) / (2.0 \* C)



def calculate\_work\_hours(entry\_time, exit\_time):

&#x20;   dt1 = datetime.combine(today, entry\_time)

&#x20;   dt2 = datetime.combine(today, exit\_time)

&#x20;   return str((dt2 - dt1)).split(".")\[0]



\# ================= LOAD FACES =================

known\_encodings = \[]

known\_names = \[]



for file in os.listdir(KNOWN\_FACES\_DIR):

&#x20;   if file.lower().endswith((".jpg", ".png")):

&#x20;       path = os.path.join(KNOWN\_FACES\_DIR, file)

&#x20;       image = face\_recognition.load\_image\_file(path)

&#x20;       enc = face\_recognition.face\_encodings(image)

&#x20;       if enc:

&#x20;           known\_encodings.append(enc\[0])

&#x20;           known\_names.append(os.path.splitext(file)\[0])



\# ================= MYSQL =================

db = mysql.connector.connect(

&#x20;   host="localhost",

&#x20;   user="root",

&#x20;   password="nandhu02##",

&#x20;   database="face\_attendance"

)

cursor = db.cursor()



\# ================= RESUME FUNCTION =================

def open\_resume():

&#x20;   global current\_name



&#x20;   if not current\_name or current\_name == "Unknown":

&#x20;       print("❌ No recognized face")

&#x20;       return



&#x20;   for file in os.listdir(RESUME\_FOLDER):

&#x20;       if file.lower().startswith(current\_name.lower()):

&#x20;           os.startfile(os.path.join(RESUME\_FOLDER, file))

&#x20;           print("📄 Resume opened")

&#x20;           return



&#x20;   print("❌ Resume not found")



\# ================= TKINTER =================

root = tk.Tk()

root.title("Face Attendance")

root.geometry("300x200")



\# ================= CAMERA FUNCTION =================

def start\_camera():

&#x20;   global current\_name



&#x20;   blink\_counter = 0

&#x20;   blink\_detected = False



&#x20;   cam = cv2.VideoCapture(0, cv2.CAP\_DSHOW)



&#x20;   if not cam.isOpened():

&#x20;       print("❌ Camera not working")

&#x20;       return



&#x20;   mp\_face\_mesh = mp.solutions.face\_mesh

&#x20;   face\_mesh = mp\_face\_mesh.FaceMesh(refine\_landmarks=True)



&#x20;   while True:

&#x20;       ret, frame = cam.read()

&#x20;       if not ret:

&#x20;           break



&#x20;       h, w, \_ = frame.shape

&#x20;       rgb = cv2.cvtColor(frame, cv2.COLOR\_BGR2RGB)



&#x20;       # ===== BLINK DETECTION =====

&#x20;       results = face\_mesh.process(rgb)

&#x20;       if results.multi\_face\_landmarks:

&#x20;           for face\_landmarks in results.multi\_face\_landmarks:

&#x20;               left\_ear = eye\_aspect\_ratio(LEFT\_EYE, face\_landmarks.landmark, w, h)

&#x20;               right\_ear = eye\_aspect\_ratio(RIGHT\_EYE, face\_landmarks.landmark, w, h)

&#x20;               ear = (left\_ear + right\_ear) / 2.0



&#x20;               if ear < EAR\_THRESHOLD:

&#x20;                   blink\_counter += 1

&#x20;               else:

&#x20;                   if blink\_counter >= BLINK\_FRAMES:

&#x20;                       blink\_detected = True

&#x20;                       print("👁 Blink Detected")

&#x20;                   blink\_counter = 0



&#x20;       locations = face\_recognition.face\_locations(rgb)

&#x20;       encodings = face\_recognition.face\_encodings(rgb, locations)



&#x20;       for encoding, (top, right, bottom, left) in zip(encodings, locations):



&#x20;           name = "Unknown"

&#x20;           emotion = "neutral"

&#x20;           temperature = round(random.uniform(36.0, 37.5), 1)



&#x20;           if known\_encodings:

&#x20;               distances = face\_recognition.face\_distance(known\_encodings, encoding)

&#x20;               best\_match = np.argmin(distances)

&#x20;               if distances\[best\_match] < 0.6:

&#x20;                   name = known\_names\[best\_match]



&#x20;           current\_name = name  # ✅ important for resume



&#x20;           # ===== EMOTION =====

&#x20;           face\_crop = frame\[top:bottom, left:right]

&#x20;           if face\_crop.shape\[0] > 20 and face\_crop.shape\[1] > 20:

&#x20;               try:

&#x20;                   result = DeepFace.analyze(

&#x20;                       face\_crop,

&#x20;                       actions=\["emotion"],

&#x20;                       enforce\_detection=False,

&#x20;                       silent=True

&#x20;                   )

&#x20;                   emotion = result\[0]\["dominant\_emotion"]

&#x20;               except:

&#x20;                   pass



&#x20;           # ===== DATABASE =====

&#x20;           if name in known\_names:



&#x20;               cursor.execute("""

&#x20;                   SELECT id, entry\_time, exit\_time

&#x20;                   FROM attendance

&#x20;                   WHERE name=%s AND date=%s

&#x20;                   ORDER BY id DESC LIMIT 1

&#x20;               """, (name, today))



&#x20;               record = cursor.fetchone()

&#x20;               now = datetime.now()



&#x20;               # ENTRY

&#x20;               if record is None:

&#x20;                   cursor.execute("""

&#x20;                       INSERT INTO attendance

&#x20;                       (name, date, entry\_time, entry\_emotion, entry\_temperature)

&#x20;                       VALUES (%s, %s, %s, %s, %s)

&#x20;                   """, (name, today, now.time(), emotion, temperature))

&#x20;                   db.commit()

&#x20;                   print(f"✅ {name} ENTRY SAVED")



&#x20;               # EXIT

&#x20;               else:

&#x20;                   attendance\_id = record\[0]

&#x20;                   entry\_time = record\[1]



&#x20;                   if isinstance(entry\_time, timedelta):

&#x20;                       entry\_time = (datetime.min + entry\_time).time()



&#x20;                   entry\_datetime = datetime.combine(today, entry\_time)

&#x20;                   gap = (now - entry\_datetime).total\_seconds()



&#x20;                   if record\[2] is None and gap >= EXIT\_GAP\_SECONDS:

&#x20;                       work\_hours = calculate\_work\_hours(entry\_time, now.time())



&#x20;                       cursor.execute("""

&#x20;                           UPDATE attendance

&#x20;                           SET exit\_time=%s,

&#x20;                               exit\_emotion=%s,

&#x20;                               exit\_temperature=%s,

&#x20;                               working\_hours=%s

&#x20;                           WHERE id=%s

&#x20;                       """, (

&#x20;                           now.time(),

&#x20;                           emotion,

&#x20;                           temperature,

&#x20;                           work\_hours,

&#x20;                           attendance\_id

&#x20;                       ))

&#x20;                       db.commit()

&#x20;                       print(f"✅ {name} EXIT UPDATED")



&#x20;           # ===== DRAW =====

&#x20;           cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)

&#x20;           cv2.putText(frame, f"{name} | {emotion} | {temperature}C",

&#x20;                       (left, top - 10),

&#x20;                       cv2.FONT\_HERSHEY\_SIMPLEX, 0.7, (0, 255, 0), 2)



&#x20;       cv2.imshow("Face Attendance", frame)



&#x20;       if cv2.waitKey(1) \& 0xFF == ord('q'):

&#x20;           break



&#x20;   cam.release()

&#x20;   cv2.destroyAllWindows()



\# ===== BUTTONS =====

start\_btn = tk.Button(root, text="Start Camera",

&#x20;                     command=lambda: Thread(target=start\_camera, daemon=True).start())

start\_btn.pack(pady=10)



resume\_btn = tk.Button(root, text="Open Resume", command=open\_resume)

resume\_btn.pack(pady=10)



root.mainloop()









