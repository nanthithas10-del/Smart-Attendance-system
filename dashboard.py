import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import mysql.connector

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="nandhu02##",
    database="face_attendance"
)
cursor = db.cursor()

root = tk.Tk()
root.title("Face Attendance Dashboard")
root.geometry("900x500")

# -------- Attendance List --------
listbox = tk.Listbox(root, width=40, height=20)
listbox.pack(side="left", padx=20, pady=20)

def load_attendance():
    listbox.delete(0, tk.END)
    cursor.execute("SELECT name, date, entry_time, exit_time FROM attendance ORDER BY id DESC")
    for row in cursor.fetchall():
        listbox.insert(tk.END, f"{row[0]} | {row[1]} | {row[2]} | {row[3]}")

load_attendance()

# -------- Profile Area --------
profile_frame = tk.Frame(root)
profile_frame.pack(side="right", padx=20, pady=20)

img_label = tk.Label(profile_frame)
img_label.pack()

info_label = tk.Label(profile_frame, text="", font=("Arial", 12))
info_label.pack(pady=10)

msg_box = tk.Text(profile_frame, height=4, width=40)
msg_box.pack()

def show_profile(event):
    selection = listbox.curselection()
    if not selection:
        return
    name = listbox.get(selection[0]).split("|")[0].strip()

    try:
        img = Image.open(f"known_faces/{name}.jpg")
        img = img.resize((150, 150))
        photo = ImageTk.PhotoImage(img)
        img_label.config(image=photo)
        img_label.image = photo
    except:
        img_label.config(text="No Image")

    info_label.config(text=f"Name: {name}\nDepartment: AI\nRole: Student")

def send_message():
    messagebox.showinfo("Message Sent", "Message sent successfully!")

send_btn = tk.Button(profile_frame, text="Send Message", command=send_message)
send_btn.pack(pady=10)

listbox.bind("<<ListboxSelect>>", show_profile)

root.mainloop()
