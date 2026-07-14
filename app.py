from flask import Flask, render_template, request, redirect, url_for, Response, send_file
import sqlite3
from datetime import datetime
import cv2
import os
import numpy as np
import pandas as pd
from io import BytesIO

app = Flask(__name__)

# ============ DATABASE ============
def init_db():
    conn = sqlite3.connect("attendance.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS students
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, roll_no TEXT UNIQUE, department TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS attendance
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, roll_no TEXT, name TEXT, date TEXT, status TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS admin
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, password TEXT)''')
    c.execute("SELECT * FROM admin WHERE username='admin'")
    if not c.fetchone():
        c.execute("INSERT INTO admin (username, password) VALUES ('admin', 'admin123')")
    conn.commit()
    conn.close()

init_db()

# ============ FACE CASCADE ============
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
recognizer = cv2.face.LBPHFaceRecognizer_create()

os.makedirs('dataset', exist_ok=True)
os.makedirs('trainer', exist_ok=True)

# ============ ROUTES ============
@app.route("/")
def login():
    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

# ============ ADMIN LOGIN ============
@app.route("/admin_login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = sqlite3.connect("attendance.db")
        c = conn.cursor()
        c.execute("SELECT * FROM admin WHERE username=? AND password=?", (username, password))
        admin = c.fetchone()
        conn.close()
        if admin:
            return redirect(url_for('admin_dashboard'))
        else:
            return '''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Error</title>
                <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
                <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
                <style>
                    body { background: linear-gradient(135deg, #0a1628, #1a2a4a); min-height: 100vh; display: flex; align-items: center; justify-content: center; font-family: 'Poppins', sans-serif; }
                    .error-card { background: white; padding: 50px; border-radius: 30px; text-align: center; max-width: 500px; width: 100%; box-shadow: 0 20px 50px rgba(0,0,0,0.5); animation: popIn 0.7s ease; }
                    .error-card i { font-size: 70px; color: #dc3545; animation: shake 0.5s ease; }
                    .error-card h2 { color: #0a1628; font-weight: 700; margin-top: 10px; }
                    .btn-dash { background: #0a1628; color: white; border-radius: 50px; padding: 12px 30px; text-decoration: none; transition: 0.3s; display: inline-block; margin-top: 10px; }
                    .btn-dash:hover { background: #1a2a4a; transform: scale(1.05); color: white; }
                    @keyframes popIn { from { opacity: 0; transform: scale(0.7); } to { opacity: 1; transform: scale(1); } }
                    @keyframes shake { 0%, 100% { transform: translateX(0); } 20%, 60% { transform: translateX(-10px); } 40%, 80% { transform: translateX(10px); } }
                </style>
            </head>
            <body>
                <div class="error-card">
                    <i class="fas fa-user-lock"></i>
                    <h2>⚠️ Invalid Admin Credentials!</h2>
                    <p>Please check your username and password.</p>
                    <a href="/admin_login" class="btn-dash"><i class="fas fa-arrow-left"></i> Try Again</a>
                </div>
            </body>
            </html>
            '''
    return render_template("admin_login.html")

@app.route("/admin_dashboard")
def admin_dashboard():
    conn = sqlite3.connect("attendance.db")
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM students")
    total_students = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM attendance WHERE status='Present'")
    present = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM attendance WHERE status='Absent'")
    absent = c.fetchone()[0]
    conn.close()
    return render_template("admin_dashboard.html", total=total_students, present=present, absent=absent)

# ============ STUDENT LOGIN (FIXED) ============
@app.route("/student_dashboard", methods=["GET", "POST"])
def student_dashboard():
    if request.method == "POST":
        roll_no = request.form["roll_no"].strip()
        
        conn = sqlite3.connect("attendance.db")
        c = conn.cursor()
        
        # Debug: Print all roll numbers to terminal
        print("=== ALL STUDENTS IN DB ===")
        c.execute("SELECT roll_no FROM students")
        for row in c.fetchall():
            print(f"'{row[0]}'")
        
        # Check if student exists
        c.execute("SELECT * FROM students WHERE roll_no = ?", (roll_no,))
        student = c.fetchone()
        
        if student:
            c.execute("SELECT * FROM attendance WHERE roll_no = ? ORDER BY date DESC", (roll_no,))
            records = c.fetchall()
            conn.close()
            
            if records:
                return render_template("student_dashboard.html", records=records, roll_no=roll_no)
            else:
                return f'''
                <!DOCTYPE html>
                <html>
                <head>
                    <title>Info</title>
                    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
                    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
                    <style>
                        body {{ background: linear-gradient(135deg, #0a1628, #1a2a4a); min-height: 100vh; display: flex; align-items: center; justify-content: center; font-family: 'Poppins', sans-serif; }}
                        .info-card {{ background: white; padding: 50px; border-radius: 30px; text-align: center; max-width: 500px; width: 100%; box-shadow: 0 20px 50px rgba(0,0,0,0.5); animation: popIn 0.7s ease; }}
                        .info-card i {{ font-size: 70px; color: #ffc107; }}
                        .info-card h2 {{ color: #0a1628; font-weight: 700; margin-top: 10px; }}
                        .btn-dash {{ background: #0a1628; color: white; border-radius: 50px; padding: 12px 30px; text-decoration: none; transition: 0.3s; display: inline-block; margin-top: 10px; }}
                        .btn-dash:hover {{ background: #1a2a4a; transform: scale(1.05); color: white; }}
                        @keyframes popIn {{ from {{ opacity: 0; transform: scale(0.7); }} to {{ opacity: 1; transform: scale(1); }} }}
                    </style>
                </head>
                <body>
                    <div class="info-card">
                        <i class="fas fa-info-circle"></i>
                        <h2>ℹ️ No Attendance Yet</h2>
                        <p>No attendance records found for Roll No: <strong>{roll_no}</strong></p>
                        <p style="color:#888; font-size:14px;">Please mark attendance first (Manual or Auto).</p>
                        <a href="/student_dashboard" class="btn-dash"><i class="fas fa-arrow-left"></i> Try Again</a>
                    </div>
                </body>
                </html>
                '''
        else:
            conn.close()
            return f'''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Error</title>
                <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
                <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
                <style>
                    body {{ background: linear-gradient(135deg, #0a1628, #1a2a4a); min-height: 100vh; display: flex; align-items: center; justify-content: center; font-family: 'Poppins', sans-serif; }}
                    .error-card {{ background: white; padding: 50px; border-radius: 30px; text-align: center; max-width: 500px; width: 100%; box-shadow: 0 20px 50px rgba(0,0,0,0.5); animation: popIn 0.7s ease; }}
                    .error-card i {{ font-size: 70px; color: #dc3545; animation: shake 0.5s ease; }}
                    .error-card h2 {{ color: #0a1628; font-weight: 700; margin-top: 10px; }}
                    .btn-dash {{ background: #0a1628; color: white; border-radius: 50px; padding: 12px 30px; text-decoration: none; transition: 0.3s; display: inline-block; margin-top: 10px; }}
                    .btn-dash:hover {{ background: #1a2a4a; transform: scale(1.05); color: white; }}
                    @keyframes popIn {{ from {{ opacity: 0; transform: scale(0.7); }} to {{ opacity: 1; transform: scale(1); }} }}
                    @keyframes shake {{ 0%, 100% {{ transform: translateX(0); }} 20%, 60% {{ transform: translateX(-10px); }} 40%, 80% {{ transform: translateX(10px); }} }}
                </style>
            </head>
            <body>
                <div class="error-card">
                    <i class="fas fa-user-graduate"></i>
                    <h2>⚠️ Student Not Found!</h2>
                    <p>No student found with Roll No: <strong>{roll_no}</strong></p>
                    <a href="/student_dashboard" class="btn-dash"><i class="fas fa-arrow-left"></i> Try Again</a>
                </div>
            </body>
            </html>
            '''
    return render_template("student_login.html")

# ============ ADD STUDENT ============
@app.route("/add_student", methods=["GET", "POST"])
def add_student():
    if request.method == "POST":
        name = request.form["name"]
        roll_no = request.form["roll_no"].strip()
        dept = request.form["department"]
        
        conn = sqlite3.connect("attendance.db")
        c = conn.cursor()
        try:
            c.execute("INSERT INTO students (name, roll_no, department) VALUES (?,?,?)", (name, roll_no, dept))
            conn.commit()
            conn.close()
            os.makedirs(f'dataset/{roll_no}', exist_ok=True)
            
            return f'''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Success</title>
                <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
                <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
                <style>
                    body {{
                        background: linear-gradient(135deg, #0a1628, #1a2a4a);
                        min-height: 100vh;
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        font-family: 'Poppins', sans-serif;
                    }}
                    .success-card {{
                        background: white;
                        padding: 50px;
                        border-radius: 30px;
                        text-align: center;
                        max-width: 500px;
                        width: 100%;
                        box-shadow: 0 20px 50px rgba(0,0,0,0.5);
                        animation: popIn 0.7s ease;
                    }}
                    .success-card i {{
                        font-size: 70px;
                        color: #28a745;
                        animation: bounce 1.5s infinite;
                    }}
                    .success-card h2 {{
                        color: #0a1628;
                        font-weight: 700;
                        margin-top: 10px;
                    }}
                    .btn-capture {{
                        background: #0a1628;
                        color: white;
                        border-radius: 50px;
                        padding: 12px 30px;
                        text-decoration: none;
                        transition: 0.3s;
                        display: inline-block;
                        margin: 5px;
                    }}
                    .btn-capture:hover {{
                        background: #1a2a4a;
                        transform: scale(1.05);
                        color: white;
                    }}
                    .btn-dash {{
                        background: #6c757d;
                        color: white;
                        border-radius: 50px;
                        padding: 12px 30px;
                        text-decoration: none;
                        transition: 0.3s;
                        display: inline-block;
                        margin: 5px;
                    }}
                    .btn-dash:hover {{
                        background: #5a6268;
                        transform: scale(1.05);
                        color: white;
                    }}
                    @keyframes popIn {{
                        from {{ opacity: 0; transform: scale(0.7); }}
                        to {{ opacity: 1; transform: scale(1); }}
                    }}
                    @keyframes bounce {{
                        0% {{ transform: scale(1); }}
                        50% {{ transform: scale(1.1); }}
                        100% {{ transform: scale(1); }}
                    }}
                </style>
            </head>
            <body>
                <div class="success-card">
                    <i class="fas fa-check-circle"></i>
                    <h2>✅ Student {name} Added!</h2>
                    <p>Roll No: <strong>{roll_no}</strong><br>Department: <strong>{dept}</strong></p>
                    <a href="/capture_faces/{roll_no}" class="btn-capture"><i class="fas fa-camera"></i> Capture Faces</a>
                    <a href="/dashboard" class="btn-dash"><i class="fas fa-arrow-left"></i> Dashboard</a>
                </div>
            </body>
            </html>
            '''
        except:
            conn.close()
            return '''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Error</title>
                <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
                <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
                <style>
                    body { background: linear-gradient(135deg, #0a1628, #1a2a4a); min-height: 100vh; display: flex; align-items: center; justify-content: center; font-family: 'Poppins', sans-serif; }
                    .error-card { background: white; padding: 50px; border-radius: 30px; text-align: center; max-width: 500px; width: 100%; box-shadow: 0 20px 50px rgba(0,0,0,0.5); animation: popIn 0.7s ease; }
                    .error-card i { font-size: 70px; color: #dc3545; animation: bounce 1.5s infinite; }
                    .error-card h2 { color: #0a1628; font-weight: 700; margin-top: 10px; }
                    .btn-dash { background: #0a1628; color: white; border-radius: 50px; padding: 12px 30px; text-decoration: none; transition: 0.3s; display: inline-block; margin-top: 10px; }
                    .btn-dash:hover { background: #1a2a4a; transform: scale(1.05); color: white; }
                    @keyframes popIn { from { opacity: 0; transform: scale(0.7); } to { opacity: 1; transform: scale(1); } }
                    @keyframes bounce { 0% { transform: scale(1); } 50% { transform: scale(1.1); } 100% { transform: scale(1); } }
                </style>
            </head>
            <body>
                <div class="error-card">
                    <i class="fas fa-exclamation-circle"></i>
                    <h2>⚠️ Roll No Already Exists!</h2>
                    <p>Please use a different Roll Number.</p>
                    <a href="/dashboard" class="btn-dash"><i class="fas fa-arrow-left"></i> Dashboard</a>
                </div>
            </body>
            </html>
            '''
    return render_template("add_student.html")

# ============ CAPTURE FACES ============
@app.route("/capture_faces/<roll_no>")
def capture_faces(roll_no):
    return render_template("capture.html", roll_no=roll_no)

@app.route("/capture_video/<roll_no>")
def capture_video(roll_no):
    def gen():
        cam = cv2.VideoCapture(0)
        count = 0
        while count < 30:
            ret, frame = cam.read()
            if not ret: break
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.3, 5)
            for (x,y,w,h) in faces:
                count += 1
                cv2.imwrite(f'dataset/{roll_no}/face_{count}.jpg', gray[y:y+h, x:x+w])
                cv2.rectangle(frame, (x,y), (x+w, y+h), (0,255,0), 2)
            ret, buffer = cv2.imencode('.jpg', frame)
            yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
        cam.release()
    return Response(gen(), mimetype='multipart/x-mixed-replace; boundary=frame')

# ============ TRAIN FACES ============
@app.route("/train_faces")
def train_faces():
    faces = []
    ids = []
    for roll_no in os.listdir('dataset'):
        for fname in os.listdir(f'dataset/{roll_no}'):
            img = cv2.imread(f'dataset/{roll_no}/{fname}', cv2.IMREAD_GRAYSCALE)
            if img is not None:
                faces.append(img)
                ids.append(int(roll_no))
    
    if not faces:
        return '''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Error</title>
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
            <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
            <style>
                body { background: linear-gradient(135deg, #0a1628, #1a2a4a); min-height: 100vh; display: flex; align-items: center; justify-content: center; font-family: 'Poppins', sans-serif; }
                .error-card { background: white; padding: 50px; border-radius: 30px; text-align: center; max-width: 500px; width: 100%; box-shadow: 0 20px 50px rgba(0,0,0,0.5); animation: popIn 0.7s ease; }
                .error-card i { font-size: 70px; color: #ffc107; }
                .error-card h2 { color: #0a1628; font-weight: 700; margin-top: 10px; }
                .btn-dash { background: #0a1628; color: white; border-radius: 50px; padding: 12px 30px; text-decoration: none; transition: 0.3s; display: inline-block; margin-top: 10px; }
                .btn-dash:hover { background: #1a2a4a; transform: scale(1.05); color: white; }
                @keyframes popIn { from { opacity: 0; transform: scale(0.7); } to { opacity: 1; transform: scale(1); } }
            </style>
        </head>
        <body>
            <div class="error-card">
                <i class="fas fa-exclamation-triangle"></i>
                <h2>⚠️ No Faces Found!</h2>
                <p>Please capture faces first.</p>
                <a href="/dashboard" class="btn-dash"><i class="fas fa-arrow-left"></i> Go Back</a>
            </div>
        </body>
        </html>
        '''
    
    recognizer.train(faces, np.array(ids))
    recognizer.save('trainer/trainer.yml')
    
    return '''
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Training Complete</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body {
                height: 100vh;
                background: linear-gradient(135deg, #0a1628, #1a2a4a);
                display: flex;
                align-items: center;
                justify-content: center;
                font-family: 'Poppins', sans-serif;
            }
            .success-card {
                background: white;
                padding: 50px 40px;
                border-radius: 30px;
                text-align: center;
                max-width: 500px;
                width: 100%;
                box-shadow: 0 30px 60px rgba(0,0,0,0.6);
                animation: popIn 0.7s ease;
            }
            .success-card i {
                font-size: 80px;
                color: #0a1628;
                animation: bounce 1.5s infinite;
            }
            .success-card h2 {
                color: #0a1628;
                font-weight: 700;
                margin-top: 10px;
            }
            .success-card p {
                color: #555;
                font-size: 16px;
            }
            .btn-dashboard {
                background: #0a1628;
                color: white;
                border-radius: 50px;
                padding: 12px 35px;
                font-weight: 600;
                text-decoration: none;
                transition: 0.3s;
                display: inline-block;
                margin-top: 10px;
            }
            .btn-dashboard:hover {
                background: #1a2a4a;
                transform: scale(1.05);
                box-shadow: 0 10px 25px rgba(10,22,40,0.4);
                color: white;
            }
            @keyframes popIn {
                from { opacity: 0; transform: scale(0.7); }
                to { opacity: 1; transform: scale(1); }
            }
            @keyframes bounce {
                0% { transform: scale(1); }
                50% { transform: scale(1.1); }
                100% { transform: scale(1); }
            }
        </style>
    </head>
    <body>
        <div class="success-card">
            <i class="fas fa-check-circle"></i>
            <h2>🎉 Training Complete!</h2>
            <p>Face recognition model successfully trained.<br>You can now use Auto Face Attendance.</p>
            <a href="/dashboard" class="btn-dashboard"><i class="fas fa-arrow-left"></i> Go to Dashboard</a>
        </div>
    </body>
    </html>
    '''

# ============ AUTO ATTENDANCE ============
@app.route("/auto_attendance")
def auto_attendance():
    if not os.path.exists('trainer/trainer.yml'):
        return '''
        <!DOCTYPE html>
        <html>
        <head><title>Error</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
        <style>
            body { background: linear-gradient(135deg, #0a1628, #1a2a4a); min-height: 100vh; display: flex; align-items: center; justify-content: center; font-family: 'Poppins', sans-serif; }
            .card { background: white; padding: 50px; border-radius: 30px; text-align: center; animation: popIn 0.7s ease; box-shadow: 0 20px 50px rgba(0,0,0,0.5); }
            .card i { font-size: 70px; color: #ffc107; }
            @keyframes popIn { from { opacity: 0; transform: scale(0.7); } to { opacity: 1; transform: scale(1); } }
        </style>
        </head>
        <body>
        <div class="card">
            <i class="fas fa-exclamation-triangle"></i>
            <h2 class="text-warning">⚠️ Trainer Not Found!</h2>
            <p>Please Train Faces first.</p>
            <a href="/dashboard" class="btn btn-dark mt-3">Go Back</a>
        </div>
        </body>
        </html>
        '''
    
    recognizer.read('trainer/trainer.yml')
    cam = cv2.VideoCapture(0)
    
    if not cam.isOpened():
        return '''
        <!DOCTYPE html>
        <html>
        <head><title>Camera Error</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
        <style>
            body { background: linear-gradient(135deg, #0a1628, #1a2a4a); min-height: 100vh; display: flex; align-items: center; justify-content: center; font-family: 'Poppins', sans-serif; }
            .card { background: white; padding: 50px; border-radius: 30px; text-align: center; animation: popIn 0.7s ease; box-shadow: 0 20px 50px rgba(0,0,0,0.5); }
            .card i { font-size: 70px; color: #dc3545; }
            @keyframes popIn { from { opacity: 0; transform: scale(0.7); } to { opacity: 1; transform: scale(1); } }
        </style>
        </head>
        <body>
        <div class="card">
            <i class="fas fa-camera"></i>
            <h2 class="text-danger">⚠️ Camera Not Accessible!</h2>
            <p>Please check your camera connection.</p>
            <a href="/dashboard" class="btn btn-dark mt-3">Go Back</a>
        </div>
        </body>
        </html>
        '''
    
    marked = set()
    while True:
        ret, frame = cam.read()
        if not ret:
            break
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)
        
        for (x, y, w, h) in faces:
            roi = gray[y:y+h, x:x+w]
            id_, conf = recognizer.predict(roi)
            
            if conf < 100:
                conn = sqlite3.connect("attendance.db")
                c = conn.cursor()
                c.execute("SELECT name FROM students WHERE roll_no=?", (str(id_),))
                student = c.fetchone()
                
                if student and str(id_) not in marked:
                    name = student[0]
                    date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    c.execute("INSERT INTO attendance (roll_no, name, date, status) VALUES (?,?,?,?)",
                              (str(id_), name, date, "Present"))
                    conn.commit()
                    marked.add(str(id_))
                    cv2.putText(frame, f"✅ {name} - Present ({conf:.2f}%)", (x, y-10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                else:
                    cv2.putText(frame, f"Already Marked: {student[0] if student else 'Unknown'}", (x, y-10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
                conn.close()
            else:
                cv2.putText(frame, "❌ Unknown Face", (x, y-10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
        
        cv2.imshow("Auto Attendance - Press 'q' to quit", frame)
        if cv2.waitKey(1) == ord('q'):
            break
    
    cam.release()
    cv2.destroyAllWindows()
    return redirect(url_for('view_attendance'))

# ============ MANUAL ATTENDANCE ============
@app.route("/attendance", methods=["GET", "POST"])
def attendance():
    if request.method == "POST":
        roll_no = request.form["roll_no"].strip()
        status = request.form["status"]
        
        conn = sqlite3.connect("attendance.db")
        c = conn.cursor()
        
        # Check if student exists
        c.execute("SELECT name FROM students WHERE roll_no=?", (roll_no,))
        student = c.fetchone()
        
        if student:
            name = student[0]
            date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            c.execute("INSERT INTO attendance (roll_no, name, date, status) VALUES (?,?,?,?)",
                      (roll_no, name, date, status))
            conn.commit()
            conn.close()
            return '''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Success</title>
                <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
                <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
                <style>
                    body {
                        background: linear-gradient(135deg, #0a1628, #1a2a4a);
                        min-height: 100vh;
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        font-family: 'Poppins', sans-serif;
                    }
                    .card {
                        background: white;
                        padding: 50px;
                        border-radius: 30px;
                        text-align: center;
                        animation: popIn 0.7s ease;
                        box-shadow: 0 20px 50px rgba(0,0,0,0.5);
                    }
                    .card i { font-size: 70px; color: #28a745; }
                    .btn-dash {
                        background: #0a1628;
                        color: white;
                        border-radius: 50px;
                        padding: 10px 30px;
                        text-decoration: none;
                        transition: 0.3s;
                        display: inline-block;
                        margin-top: 10px;
                    }
                    .btn-dash:hover {
                        background: #1a2a4a;
                        transform: scale(1.05);
                        color: white;
                    }
                    @keyframes popIn {
                        from { opacity: 0; transform: scale(0.7); }
                        to { opacity: 1; transform: scale(1); }
                    }
                </style>
            </head>
            <body>
                <div class="card">
                    <i class="fas fa-check-circle"></i>
                    <h2 class="text-success">✅ Attendance Marked!</h2>
                    <a href="/dashboard" class="btn-dash">⬅ Go Back</a>
                </div>
            </body>
            </html>
            '''
        else:
            conn.close()
            return f'''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Error</title>
                <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
                <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
                <style>
                    body {{
                        background: linear-gradient(135deg, #0a1628, #1a2a4a);
                        min-height: 100vh;
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        font-family: 'Poppins', sans-serif;
                    }}
                    .card {{
                        background: white;
                        padding: 50px;
                        border-radius: 30px;
                        text-align: center;
                        animation: popIn 0.7s ease;
                        box-shadow: 0 20px 50px rgba(0,0,0,0.5);
                    }}
                    .card i {{ font-size: 70px; color: #dc3545; }}
                    .btn-dash {{
                        background: #0a1628;
                        color: white;
                        border-radius: 50px;
                        padding: 10px 30px;
                        text-decoration: none;
                        transition: 0.3s;
                        display: inline-block;
                        margin-top: 10px;
                    }}
                    .btn-dash:hover {{
                        background: #1a2a4a;
                        transform: scale(1.05);
                        color: white;
                    }}
                    @keyframes popIn {{
                        from {{ opacity: 0; transform: scale(0.7); }}
                        to {{ opacity: 1; transform: scale(1); }}
                    }}
                </style>
            </head>
            <body>
                <div class="card">
                    <i class="fas fa-exclamation-circle"></i>
                    <h2 class="text-danger">⚠️ Student Not Found!</h2>
                    <p>No student found with Roll No: <strong>{roll_no}</strong></p>
                    <a href="/dashboard" class="btn-dash">⬅ Go Back</a>
                </div>
            </body>
            </html>
            '''
    return render_template("attendance.html")

# ============ VIEW ATTENDANCE ============
@app.route("/view_attendance")
def view_attendance():
    conn = sqlite3.connect("attendance.db")
    c = conn.cursor()
    c.execute("SELECT * FROM attendance ORDER BY date DESC")
    records = c.fetchall()
    conn.close()
    return render_template("view_attendance.html", records=records)

# ============ DELETE ATTENDANCE ============
@app.route("/delete_attendance")
def delete_attendance():
    conn = sqlite3.connect("attendance.db")
    c = conn.cursor()
    c.execute("DELETE FROM attendance")
    conn.commit()
    conn.close()
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Deleted</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
        <style>
            body {
                background: linear-gradient(135deg, #0a1628, #1a2a4a);
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
                font-family: 'Poppins', sans-serif;
            }
            .card {
                background: white;
                padding: 50px;
                border-radius: 30px;
                text-align: center;
                animation: popIn 0.7s ease;
                box-shadow: 0 20px 50px rgba(0,0,0,0.5);
            }
            .card i { font-size: 70px; color: #28a745; }
            .btn-dash {
                background: #0a1628;
                color: white;
                border-radius: 50px;
                padding: 10px 30px;
                text-decoration: none;
                transition: 0.3s;
                display: inline-block;
                margin-top: 10px;
            }
            .btn-dash:hover {
                background: #1a2a4a;
                transform: scale(1.05);
                color: white;
            }
            @keyframes popIn {
                from { opacity: 0; transform: scale(0.7); }
                to { opacity: 1; transform: scale(1); }
            }
        </style>
    </head>
    <body>
        <div class="card">
            <i class="fas fa-check-circle"></i>
            <h2 class="text-success">✅ Attendance Deleted!</h2>
            <p>All records cleared successfully.</p>
            <a href="/dashboard" class="btn-dash">⬅ Go Back</a>
        </div>
    </body>
    </html>
    '''

# ============ EXPORT EXCEL ============
@app.route("/export_excel")
def export_excel():
    conn = sqlite3.connect("attendance.db")
    df = pd.read_sql_query("SELECT * FROM attendance ORDER BY date DESC", conn)
    conn.close()
    if df.empty:
        return '''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Error</title>
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
            <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
            <style>
                body { background: linear-gradient(135deg, #0a1628, #1a2a4a); min-height: 100vh; display: flex; align-items: center; justify-content: center; font-family: 'Poppins', sans-serif; }
                .card { background: white; padding: 50px; border-radius: 30px; text-align: center; animation: popIn 0.7s ease; box-shadow: 0 20px 50px rgba(0,0,0,0.5); }
                .card i { font-size: 70px; color: #ffc107; }
                @keyframes popIn { from { opacity: 0; transform: scale(0.7); } to { opacity: 1; transform: scale(1); } }
            </style>
        </head>
        <body>
            <div class="card">
                <i class="fas fa-exclamation-triangle"></i>
                <h2 class="text-warning">⚠️ No Data!</h2>
                <p>No attendance records to export.</p>
                <a href="/dashboard" class="btn btn-dark mt-3">Go Back</a>
            </div>
        </body>
        </html>
        '''
    
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Attendance')
    output.seek(0)
    
    return send_file(output, download_name='attendance_report.xlsx', as_attachment=True)

# ============ LOGOUT ============
@app.route("/logout")
def logout():
    return redirect(url_for('login'))

# ============ MAIN ============
if __name__ == "__main__":
    import os
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)