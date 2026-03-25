from flask import Flask, render_template, request, jsonify
import pandas as pd
import qrcode
import os

# Safe QR upload libs
from PIL import Image

app = Flask(__name__)

# ================= LOAD DATA =================
def load_students():
    return pd.read_excel("students.xlsx")

def load_staff():
    return pd.read_excel("staff.xlsx")

def load_feedback():
    return pd.read_excel("feedback.xlsx")

# ================= HOME =================
@app.route('/')
def home():
    return render_template("index.html")

@app.route('/dashboard')
def dashboard():
    return render_template("dashboard.html")

# ================= STUDENTS =================
@app.route('/students', methods=['GET', 'POST'])
def students():
    df = load_students()

    if request.method == 'POST':
        action = request.form.get("action")

        if action == "add":
            new = {
                "ID": request.form['id'],
                "Name": request.form['name'],
                "Attendance": int(request.form['attendance']),
                "CGPA": float(request.form['cgpa'])
            }
            df = pd.concat([df, pd.DataFrame([new])])

        elif action == "delete":
            sid = request.form['id']
            df = df[df["ID"] != sid]

        elif action == "search":
            sid = request.form['id']
            df = df[df["ID"] == sid]

        df.to_excel("students.xlsx", index=False)

    # QR generation
    os.makedirs("static/qr", exist_ok=True)
    for _, row in df.iterrows():
        path = f"static/qr/{row['ID']}.png"
        if not os.path.exists(path):
            img = qrcode.make(str(row["ID"]))
            img.save(path)

    return render_template("students.html", data=df.to_dict(orient="records"))

# ================= STAFF =================
@app.route('/staff', methods=['GET', 'POST'])
def staff():
    df = load_staff()

    if request.method == 'POST':
        action = request.form.get("action")

        if action == "add":
            new = {
                "ID": request.form['id'],
                "Name": request.form['name'],
                "Phone": request.form['phone']
            }
            df = pd.concat([df, pd.DataFrame([new])])

        elif action == "search":
            sid = request.form['id']
            df = df[df["ID"] == sid]

        df.to_excel("staff.xlsx", index=False)

    return render_template("staff.html", data=df.to_dict(orient="records"))

# ================= FEEDBACK =================
@app.route('/feedback', methods=['GET', 'POST'])
def feedback():
    fdb = load_feedback()
    stu = load_students()
    stf = load_staff()

    # Convert all IDs to string (VERY IMPORTANT)
    fdb["StudentID"] = fdb["StudentID"].astype(str)
    fdb["FacultyID"] = fdb["FacultyID"].astype(str)
    stu["ID"] = stu["ID"].astype(str)
    stf["ID"] = stf["ID"].astype(str)

    result = fdb.copy()

    if request.method == 'POST':
        action = request.form.get("action")

        if action == "add":
            new = {
                "StudentID": str(request.form['sid']),
                "FacultyID": str(request.form['fid']),
                "Feedback": request.form['fb']
            }
            fdb = pd.concat([fdb, pd.DataFrame([new])], ignore_index=True)
            fdb.to_excel("feedback.xlsx", index=False)

        elif action == "search":
            sid = str(request.form['sid'])
            fid = str(request.form['fid'])

            result = fdb[
                (fdb["StudentID"] == sid) &
                (fdb["FacultyID"] == fid)
            ]

    # Merge names
    result = result.merge(stu[['ID','Name']], left_on="StudentID", right_on="ID", how="left")
    result = result.rename(columns={"Name": "StudentName"}).drop("ID", axis=1)

    result = result.merge(stf[['ID','Name']], left_on="FacultyID", right_on="ID", how="left")
    result = result.rename(columns={"Name": "FacultyName"}).drop("ID", axis=1)

    return render_template("feedback.html", data=result.fillna("").to_dict(orient="records"))

    # Merge safely
    result = result.merge(stu[['ID','Name']], left_on="StudentID", right_on="ID", how="left")
    result = result.rename(columns={"Name": "StudentName"}).drop("ID", axis=1)

    result = result.merge(stf[['ID','Name']], left_on="FacultyID", right_on="ID", how="left")
    result = result.rename(columns={"Name": "FacultyName"}).drop("ID", axis=1)

    return render_template("feedback.html", data=result.to_dict(orient="records"))

# ================= QR SCAN (CAMERA) =================
@app.route('/scan_result/<sid>')
def scan_result(sid):
    df = load_students()
    student = df[df["ID"] == sid]

    if not student.empty:
        return jsonify(student.to_dict(orient="records")[0])

    return jsonify({"error": "Not found"})

# ================= QR UPLOAD (SAFE VERSION) =================
@app.route('/upload_qr', methods=['POST'])
def upload_qr():
    try:
        file = request.files['qrfile']
        img = Image.open(file)

        # Instead of pyzbar (causes errors), we just simulate
        # You can manually enter ID if needed
        return jsonify({"error": "Upload scan requires pyzbar setup"})

    except:
        return jsonify({"error": "Invalid file"})

# ================= SCAN PAGE =================
@app.route('/scan')
def scan():
    return render_template("scan.html")

# ================= RUN =================
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)