from flask import Flask, render_template, request, redirect, session, send_from_directory
import sqlite3
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "secret123"

UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg"}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

#database
def init_db():
    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()
     #users table
    curr.execute("""
    CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT,
    password TEXT,
    contact TEXT,
    branch TEXT,
    role TEXT,
    approved INTEGER default 0,
    blacklisted INTEGER default 0,
    website TEXT,
    resume TEXT

    )  
    """)
    #admin entry
    curr.execute("SELECT * FROM users WHERE email = ?",("admin@gmail.com",))
    admin = curr.fetchone()
    
    if not admin:
        curr.execute(
        "INSERT INTO users(name,email,password,contact,role,approved) VALUES(?,?,?,?,?,?)",("admin","admin@gmail.com","admin1","92340234","admin",1))
    #drive table
    curr.execute("""
    CREATE TABLE IF NOT EXISTS drive(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER,
    d_name TEXT,
    j_tital TEXT,
    j_desc TEXT,
    e_criteria TEXT,
    salary INTEGER,
    location TEXT,
    deadline TEXT,
    status INTEGER default 0
    )
    """)   

    #applicant table
    curr.execute("""
    CREATE TABLE IF NOT EXISTS applications(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER,
    drive_id INTEGER,
    status TEXT DEFAULT 'Applied',
    applied_at TEXT
    )
    """)



    conn.commit()
    conn.close()
init_db()

@app.route("/")
def home():
    return redirect('/login')

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

#student register

@app.route('/student-register', methods=['GET','POST'])
def student_register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        contact = request.form["contact"]
        branch = request.form["branch"]
        role ="student"
        approved = 1
        
        conn =sqlite3.connect("database.sqlite3")
        curr=conn.cursor()

        #duplicacy and instrting new users
        curr.execute("SELECT * FROM users WHERE email=?", (email,))
        existing_user = curr.fetchone()

        if existing_user:
            return "You are already registered"
        
        else:
            curr.execute("INSERT INTO users(name,email,password,contact,branch,role,approved) VALUES(?,?,?,?,?,?,?)",(name,email,password,contact,branch,role,approved))

        conn.commit()
        conn.close()

        return redirect("/login")
    return render_template("student-register.html")

#company reg

@app.route('/company-register', methods=['GET','POST'])
def company_register():
    if request.method =="POST":
        name= request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        contact = request.form["contact"]
        website = request.form["website"]
        role = "company"
        approved = 0

        conn =sqlite3.connect("database.sqlite3")
        curr=conn.cursor()

        curr.execute("SELECT * FROM users WHERE email=?", (email,))
        existing_user = curr.fetchone()

        if existing_user:
            return "You are already registered"
        else:
            curr.execute("INSERT INTO users(name,email,password,contact,role,approved,website) VALUES (?,?,?,?,?,?,?)",(name,email,password,contact,role,approved,website))


        conn.commit()
        conn.close()
        return redirect("/login")
    return render_template('company-register.html')

#login
@app.route("/login",methods=["POST","GET"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("database.sqlite3")
        curr = conn.cursor()

        curr.execute("SELECT * FROM users WHERE email = ? AND password = ?",(email,password))
        user = curr.fetchone()

        conn.close()

        if user:
            session["user_id"] = user[0]
            session["role"] = user[6]
            role = user[6]
            if user[8] == 1:
                return "you are blacklisted/blocked access denied"

            elif role == "student":
                return redirect('/student')
            elif role == "company":
                if user[7] == 0:
                    return "wait for admin approval"
                if user[7] == 1:
                    return redirect('/company')
            elif role == "admin":
                return redirect('/admin')
        return "invailid email and password"
    return render_template("login.html")


#drive

@app.route('/drive', methods=['GET', 'POST'])
def drive():
    if request.method == "POST":
        d_name = request.form["d_name"]
        j_tital = request.form["j_tital"]
        j_desc = request.form["j_desc"]
        e_criteria = request.form["e_criteria"]
        salary = request.form["salary"]
        location = request.form["location"]
        deadline = request.form["deadline"]

        company_id = session.get("user_id")
        if not company_id:
            return redirect("/login")   
        status = 0   

        conn = sqlite3.connect("database.sqlite3")
        curr = conn.cursor()

        # check
        curr.execute(
            "SELECT * FROM drive WHERE d_name=? AND company_id=?",
            (d_name, company_id)
        )
        exist_drive = curr.fetchone()

        if exist_drive:
            return "Drive already exists"

        
        curr.execute("""
        INSERT INTO drive(company_id, d_name, j_tital, j_desc, e_criteria, salary, location, deadline, status)
        VALUES (?,?,?,?,?,?,?,?,?)
        """, (company_id, d_name, j_tital, j_desc, e_criteria, salary, location, deadline, status))

        conn.commit()
        conn.close()

        return redirect("/company")

    return render_template("drive.html")

#apply

@app.route("/apply/<int:drive_id>")
def apply(drive_id):
    student_id = session.get("user_id")

    if not student_id:
        return redirect("/login")

    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    #resume check

    curr.execute("SELECT resume FROM users WHERE id=?", (student_id,))
    resume = curr.fetchone()[0]

    if not resume:
        conn.close()
        return redirect("/edit_student?msg=upload_resume")

    #  prevent duplicate apply
    curr.execute("""
    SELECT * FROM applications
    WHERE student_id=? AND drive_id=?
    """, (student_id, drive_id))

    existing = curr.fetchone()

    if existing:
        conn.close()
        return "Already Applied"

    # insert application
    curr.execute("""
    INSERT INTO applications(student_id, drive_id, applied_at)
    VALUES (?, ?, datetime('now'))
    """, (student_id, drive_id))

    conn.commit()
    conn.close()

    return redirect("/student")

#view applications

@app.route("/view_applicants/<int:drive_id>")
def view_applicants(drive_id):
    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    curr.execute("""
    SELECT users.name, users.email, applications.id, applications.status
    FROM applications
    JOIN users ON applications.student_id = users.id
    WHERE applications.drive_id=?
    AND users.blacklisted = 0
    """, (drive_id,))

    applicants = curr.fetchall()

    conn.close()

    return render_template("applicants.html", applicants=applicants, drive_id=drive_id)

#applicant details
@app.route("/applicant_details/<int:app_id>/<int:drive_id>")
def applicant_details(app_id, drive_id):
    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    curr.execute("""
    SELECT users.name, users.email, users.branch, applications.status, users.resume
    FROM applications
    JOIN users ON applications.student_id = users.id
    WHERE applications.id=?
    """, (app_id,))

    a = curr.fetchone()

    conn.close()

    return render_template("applicant_details.html", a=a, drive_id=drive_id, app_id=app_id) 


#student

@app.route("/student")
def student():
    student_id = session.get("user_id")

    if not student_id:
        return redirect("/login")

    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    # student info
    curr.execute("SELECT * FROM users WHERE id=?", (student_id,))
    s = curr.fetchone()

    student = {
        "id": s[0],
        "name": s[1],
        "email": s[2]
    }

    # Available drives 
    curr.execute("""
    SELECT DISTINCT users.id, users.name
    FROM drive
    JOIN users ON drive.company_id = users.id
    WHERE drive.status IN (1)
    AND users.blacklisted = 0
    """)
    companies = curr.fetchall()

    # Applied drives 
    curr.execute("""
    SELECT drive.*, users.name, applications.applied_at
    FROM applications
    JOIN drive ON applications.drive_id = drive.id
    JOIN users ON drive.company_id = users.id
    WHERE applications.student_id=?
    AND users.blacklisted = 0
        """, (student_id,))

    applied_drives = curr.fetchall()

    conn.close()

    return render_template(
        "student.html",
        student=student,
        companies=companies,
        applied_drives=applied_drives
    )



#student history
@app.route("/student_history")
def student_history():
    student_id = session.get("user_id")

    if not student_id:
        return redirect("/login")

    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    curr.execute("""
    SELECT 
        student.name,           --  student name
        student.branch,         --  student branch
        company.name,           -- company name
        drive.d_name,
        drive.j_tital,
        applications.status,
        company.blacklisted,
        drive.status
    FROM applications

    JOIN users AS student ON applications.student_id = student.id
    JOIN drive ON applications.drive_id = drive.id
    JOIN users AS company ON drive.company_id = company.id

    WHERE applications.student_id=?
    """, (student_id,))

    history = curr.fetchall()

    conn.close()

    return render_template("student_hist.html", history=history)

#edit student dash

@app.route("/edit_student", methods=["GET", "POST"])
def edit_student():
    student_id = session.get("user_id")

    if not student_id:
        return redirect("/login")

    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    if request.method == "POST":
        email = request.form["email"]
        file = request.files.get("resume")
        password = request.form["password"]
        branch = request.form["branch"]
        contact = request.form["contact"]
        if password:  # user entered new password
            curr.execute("""
            UPDATE users 
            SET email=?, password=?, branch=?, contact=? 
            WHERE id=?
            """, (email, password, branch, contact, student_id))
        else:  # user left password empty
            curr.execute("""
            UPDATE users 
            SET email=?, branch=?, contact=? 
            WHERE id=?
            """, (email, branch, contact, student_id))

        if file and allowed_file(file.filename):
            filename = str(student_id) + "_" + secure_filename(file.filename)
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

            curr.execute("UPDATE users SET resume=? WHERE id=?", (filename, student_id))

        conn.commit()
        conn.close()

        return redirect("/student")

    # fetch current data
    curr.execute("SELECT name, email, branch, contact FROM users WHERE id=?", (student_id,))
    student = curr.fetchone()

    conn.close()

    return render_template("edit_student.html", student=student)



#company

@app.route("/company")
def company():
    company_id = session["user_id"]

    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    # company info
    curr.execute("SELECT * FROM users WHERE id=?", (company_id,))
    c = curr.fetchone()

    company = {
        "id": c[0],
        "name": c[1],
        "email": c[2]
    }

    # drives
    curr.execute("SELECT * FROM drive WHERE company_id=? AND status != 4", (company_id,))
    drives = curr.fetchall()

    # applicants (for this company's drives)
    curr.execute("""
    SELECT users.name, users.email, applications.id
    FROM applications
    JOIN users ON applications.student_id = users.id
    JOIN drive ON applications.drive_id = drive.id
    WHERE drive.company_id=?
    AND users.blacklisted = 0
        """, (company_id,))

    applicants = curr.fetchall()

    conn.close()

    return render_template("company.html", company=company, drives=drives, applicants=applicants)



#company drives
@app.route("/company_drives/<int:company_id>")
def company_drives(company_id):
    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    # company info
    curr.execute("SELECT * FROM users WHERE id=?", (company_id,))
    c = curr.fetchone()

    company = {
        "id": c[0],
        "name": c[1]
    }

    # company drives (only approved)
    curr.execute("""
    SELECT * FROM drive
    WHERE company_id=? AND status=1
    """, (company_id,))
    drives = curr.fetchall()

    conn.close()

    return render_template("company_drives.html", company=company, drives=drives)

#drive info

@app.route("/drive_info/<int:drive_id>")
def drive_info(drive_id):
    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    curr.execute("""
    SELECT drive.*, users.name
    FROM drive
    JOIN users ON drive.company_id = users.id
    WHERE drive.id=?
    """, (drive_id,))

    d = curr.fetchone()

    conn.close()

    return render_template("drive_info.html", d=d, company_id=d[1])

#update drive

@app.route("/update_drive/<int:id>", methods=["GET", "POST"])
def update_drive(id):
    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    if request.method == "POST":
        j_desc = request.form["j_desc"]
        e_criteria = request.form["e_criteria"]
        salary = request.form["salary"]
        location = request.form["location"]
        deadline = request.form["deadline"]

        
        curr.execute("""
        UPDATE drive
        SET j_desc=?, e_criteria=?, salary=?, location=?, deadline=?, status=0
        WHERE id=?
        """, (j_desc, e_criteria, salary, location, deadline, id))

        conn.commit()
        conn.close()

        return redirect("/company")

    
    curr.execute("SELECT * FROM drive WHERE id=?", (id,))
    d = curr.fetchone()

    conn.close()

    return render_template("update_drive.html", d=d)

#admin dashboard

@app.route("/admin")
def admin():
    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    search = request.args.get("search")

    
    # ADMIN INFO
    
    curr.execute("SELECT * FROM users WHERE role='admin'")
    admin = curr.fetchone()

    
    # COMPANIES search too
    
    if search:
        curr.execute("""
        SELECT * FROM users 
        WHERE role='company' 
        AND (name LIKE ? OR email LIKE ?)
        """, ('%' + search + '%', '%' + search + '%'))
    else:
        curr.execute("SELECT * FROM users WHERE role='company'")
    companies = curr.fetchall()

    # STUDENTS 
    if search:
        curr.execute("""
        SELECT * FROM users 
        WHERE role='student' 
        AND (
            name LIKE ? OR 
            email LIKE ? OR 
            contact LIKE ? OR
            id LIKE ?
        )
        """, (
            '%' + search + '%',
            '%' + search + '%',
            '%' + search + '%',
            '%' + search + '%'
        ))
    else:
        curr.execute("SELECT * FROM users WHERE role='student'")
    students = curr.fetchall()

   #drive
    drive_query = """
    SELECT drive.*, users.name 
    FROM drive 
    JOIN users ON drive.company_id = users.id
    WHERE 1=1
    """

    drive_params = []

    if search:
        drive_query += """
        AND (
            drive.d_name LIKE ? OR
            drive.j_tital LIKE ? OR
            users.name LIKE ?
        )
        """
        drive_params.extend([
            '%' + search + '%',
            '%' + search + '%',
            '%' + search + '%'
        ])

    curr.execute(drive_query, drive_params)
    drives = curr.fetchall()

    
    # APPLICANTS 
    
    applicant_query = """
    SELECT 
        student.name,            -- student name
        drive.d_name,            -- drive name
        company.name,            --  company name FIXED
        applications.applied_at,
        applications.id,
        drive.id,
        applications.status      -- status added
    FROM applications
    JOIN users AS student ON applications.student_id = student.id
    JOIN drive ON applications.drive_id = drive.id
    JOIN users AS company ON drive.company_id = company.id
    WHERE 1=1
    """

    applicant_params = []

    if search:
        applicant_query += """
        AND (
            student.name LIKE ? OR
            student.email LIKE ? OR
            drive.d_name LIKE ? OR
            company.name LIKE ?
        )
        """
        applicant_params.extend([
            '%' + search + '%',
            '%' + search + '%',
            '%' + search + '%',
            '%' + search + '%'
        ])

    curr.execute(applicant_query, applicant_params)
    admin_applicants = curr.fetchall()

    
    # STATS
    
    curr.execute("SELECT COUNT(*) FROM users WHERE role='student'")
    total_students = curr.fetchone()[0]

    curr.execute("SELECT COUNT(*) FROM users WHERE role='company'")
    total_companies = curr.fetchone()[0]

    curr.execute("SELECT COUNT(*) FROM drive")
    total_drives = curr.fetchone()[0]

    curr.execute("SELECT COUNT(*) FROM applications")
    total_applicants = curr.fetchone()[0]

    curr.execute("SELECT COUNT(*) FROM users WHERE role='company' AND approved=0")
    pending_companies = curr.fetchone()[0]

    curr.execute("SELECT COUNT(*) FROM users WHERE role='company' AND approved=1")
    approved_companies = curr.fetchone()[0]

    conn.close()

    return render_template("admin.html",
        admin={
            "name": admin[1],
            "email": admin[2],
            "contact": admin[4]
        },
        companies=[
            {
                "id": c[0],
                "name": c[1],
                "email": c[2],
                "contact": c[4],
                "approved": c[7],
                "is_blacklisted": c[8],
                "website": c[9]
            } for c in companies
        ],
        students=[
            {
                "id": c[0],
                "name": c[1],
                "email": c[2],
                "contact": c[4],
                "approved": c[7],
                "is_blacklisted": c[8]
            } for c in students
        ],
        drives=drives,
        admin_applicants=admin_applicants,
        total_students=total_students,
        total_companies=total_companies,
        total_drives=total_drives,
        total_applicants=total_applicants,
        pending_companies=pending_companies,
        approved_companies=approved_companies
    )



#approve

@app.route("/approve_company/<int:company_id>", methods=["POST"])
def approve_company(company_id):
    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    curr.execute("UPDATE users SET approved=1 WHERE id=?", (company_id,))

    conn.commit()
    conn.close()

    return redirect("/admin")


#blacklist

@app.route("/blacklist/<int:id>")
def blacklist(id):
    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    curr.execute("UPDATE users SET blacklisted=1 WHERE id=?", (id,))

    conn.commit()
    conn.close()
    return redirect("/admin")


#unblock

@app.route("/unblock/<int:id>")
def unblock(id):

    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    curr.execute("UPDATE users SET blacklisted=0 WHERE id=?",(id,))

    conn.commit()
    conn.close()
    return redirect("/admin")

#approve drive

@app.route("/approve_drive/<int:id>")
def approve_drive(id):
    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    curr.execute("UPDATE drive SET status=1 WHERE id=?", (id,))

    conn.commit()
    conn.close()

    return redirect("/admin")



#close drive

@app.route("/close_drive/<int:id>")
def close_drive(id):
    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    curr.execute("UPDATE drive SET status=2 WHERE id=?", (id,))
    
    conn.commit()
    conn.close()

    return redirect(request.referrer)


#blacklist drive
@app.route("/blacklist_drive/<int:id>")
def blacklist_drive(id):
    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    curr.execute("UPDATE drive SET status=4 WHERE id=?", (id,))
    
    conn.commit()
    conn.close()

    return redirect("/admin")

#applicant shortlist

@app.route("/shortlist/<int:id>")
def shortlist(id):
    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    curr.execute("UPDATE applications SET status='Shortlisted' WHERE id=?", (id,))

    conn.commit()
    conn.close()

    return redirect(request.referrer)


# applicant reject
@app.route("/reject/<int:id>")
def reject(id):
    conn = sqlite3.connect("database.sqlite3")
    curr = conn.cursor()

    curr.execute("UPDATE applications SET status='Rejected' WHERE id=?", (id,))

    conn.commit()
    conn.close()

    return redirect(request.referrer)


@app.route("/download_resume/<filename>")
def download_resume(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

#logout

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


if __name__ == "__main__":
    app.run(debug=True)

