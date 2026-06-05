from flask import session, redirect
import os
from werkzeug.utils import secure_filename

def admin_required():
    if 'role' not in session or session['role'] != 'admin':
        return False
    return True

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from flask import send_file
import io

from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3

app = Flask(__name__)
UPLOAD_FOLDER = 'static/images/rooms'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

app.secret_key = 'hostel_secret_key'

# ---------- HOSTEL FEE CONFIG ----------
MONTHLY_HOSTEL_FEE = 6000
MONTHS_PER_YEAR = 12
COURSE_YEARS = 2

YEARLY_HOSTEL_FEE = MONTHLY_HOSTEL_FEE * MONTHS_PER_YEAR
TOTAL_HOSTEL_FEE = YEARLY_HOSTEL_FEE * COURSE_YEARS



# ---------- DATABASE CONNECTION ----------
def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn


# ---------- STUDENT TABLE ----------
def create_student_table():
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS student (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            register_number TEXT NOT NULL,
            department TEXT NOT NULL,
            year TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


# ---------- ROOM TABLE ----------
def create_room_table():
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS room (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_number TEXT NOT NULL,
            capacity INTEGER NOT NULL,
            image TEXT
        )
    """)
    conn.commit()
    conn.close()

# ---------- MESS MENU TABLE ----------
def create_mess_table():
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS mess_menu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day TEXT UNIQUE NOT NULL,
            breakfast TEXT,
            lunch TEXT,
            dinner TEXT,
            is_special INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


@app.route('/home')
def home():
    if 'role' not in session or session['role'] != 'admin':
        return redirect('/')

    return render_template('home.html')


@app.route("/add-student", methods=["GET", "POST"])
def add_student():
    if not admin_required():
        return redirect('/')
    if request.method == "POST":
        name = request.form["name"]
        register_number = request.form["register_number"]
        department = request.form["department"]
        year = request.form["year"]
        phone = request.form["phone"]
        email = request.form["email"]

        conn = get_db_connection()
        password = register_number  # default password

        conn.execute(
            """
            INSERT INTO student 
            (name, register_number, password, department, year, phone, email)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (name, register_number, password, department, year, phone, email)
        )

        conn.commit()
        conn.close()
        flash("New student added successfully", "success")
        return redirect(url_for("add_student"))

    return render_template("student/add_student.html")

@app.route("/students")
def view_students():
    if not admin_required():
        return redirect('/')
    conn = get_db_connection()
    students = conn.execute("SELECT * FROM student").fetchall()
    conn.close()

    return render_template("students.html", students=students)

@app.route("/edit-student/<int:student_id>", methods=["GET", "POST"])
def edit_student(student_id):
    conn = get_db_connection()

    if request.method == "POST":
        conn.execute("""
            UPDATE student
            SET name = ?, register_number = ?, department = ?, year = ?, phone = ?, email = ?
            WHERE id = ?
        """, (
            request.form["name"],
            request.form["register_number"],
            request.form["department"],
            request.form["year"],
            request.form["phone"],
            request.form["email"],
            student_id
        ))
        conn.commit()
        conn.close()
        flash("Student details have been updated", "success")
        return redirect(url_for("view_students"))

    student = conn.execute(
        "SELECT * FROM student WHERE id = ?", (student_id,)
    ).fetchone()
    conn.close()

    return render_template("student/edit_student.html", student=student)

@app.route("/delete-student/<int:student_id>")
def delete_student(student_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM student WHERE id = ?", (student_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("view_students"))

@app.route('/add_room', methods=['GET', 'POST'])
def add_room():
    if not admin_required():
        
        return redirect('/')
    if request.method == 'POST':
        room_number = request.form['room_number']
        capacity = request.form['capacity']
        image = request.files['room_image']

        # Secure filename
        filename = secure_filename(image.filename)

        # Save image to static/images/rooms/
        image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        conn = get_db_connection()
        conn.execute(
            'INSERT INTO room (room_number, capacity, image) VALUES (?, ?, ?)',
            (room_number, capacity, filename)
        )
        conn.commit()
        conn.close()

        flash("Room added successfully!", "success")
        return redirect(url_for('add_room'))


    return render_template('add_room.html')
@app.route('/edit_room/<int:room_id>', methods=['GET', 'POST'])
def edit_room(room_id):
    if not admin_required():
        return redirect('/')

    conn = get_db_connection()
    room = conn.execute(
        "SELECT * FROM room WHERE id = ?",
        (room_id,)
    ).fetchone()

    if not room:
        conn.close()
        flash("Room not found", "danger")
        return redirect('/view_rooms')

    if request.method == 'POST':
        room_number = request.form['room_number']
        capacity = request.form['capacity']
        new_image = request.files.get('room_image')

        # Default: keep existing image (may be None)
        filename = room['image']

        # If a new image is uploaded → overwrite
        if new_image and new_image.filename:
            new_filename = secure_filename(new_image.filename)
            new_image.save(os.path.join(app.config['UPLOAD_FOLDER'], new_filename))

            # Delete old image safely
            if room['image']:
                old_path = os.path.join(app.config['UPLOAD_FOLDER'], room['image'])
                if os.path.exists(old_path):
                    os.remove(old_path)

            filename = new_filename

        conn.execute(
            """
            UPDATE room
            SET room_number = ?, capacity = ?, image = ?
            WHERE id = ?
            """,
           (room_number, capacity, filename, room_id)
        )
        conn.commit()
        conn.close()

        flash("Room updated successfully!", "success")
        return redirect('/view_rooms')

    conn.close()
    return render_template('edit_room.html', room=room)


@app.route('/view_rooms')
def view_rooms():
    if not admin_required():
        return redirect('/')
    conn = get_db_connection()
    rooms = conn.execute('SELECT * FROM room').fetchall()
    conn.close()
    return render_template('view_rooms.html', rooms=rooms)

@app.route('/allocate_room/<int:student_id>', methods=['GET', 'POST'])
def allocate_room(student_id):
    
    conn = get_db_connection()

    student = conn.execute(
        'SELECT * FROM student WHERE id = ?',
        (student_id,)
    ).fetchone()

    rooms = conn.execute(
        '''
        SELECT room.id, room.room_number, room.capacity,
        COUNT(student.id) as occupied
        FROM room
        LEFT JOIN student ON room.id = student.room_id
        GROUP BY room.id
        '''
    ).fetchall()

    if request.method == 'POST':
        room_id = request.form['room_id']

        conn.execute(
            'UPDATE student SET room_id = ? WHERE id = ?',
            (room_id, student_id)
        )
        conn.commit()
        conn.close()
        flash("Room allocated successfully!", "success")
        return redirect(url_for('view_students'))

    conn.close()
    return render_template(
        'allocate_room.html',
        student=student,
        rooms=rooms
    )

@app.route('/room_status')
def room_status():
    if not admin_required():
        
        return redirect('/')
    conn = get_db_connection()

    rooms = conn.execute(
        '''
        SELECT 
            room.id,
            room.room_number,
            room.capacity,
            COUNT(student.id) AS occupied
        FROM room
        LEFT JOIN student ON room.id = student.room_id
        GROUP BY room.id
        '''
    ).fetchall()

    conn.close()
    flash("Room status updated!", "success")
    return render_template('room_status.html', rooms=rooms)

@app.route('/delete_room/<int:room_id>')
def delete_room(room_id):
    if not admin_required():
        return redirect('/')

    conn = get_db_connection()

    # Optional safety check: prevent delete if students exist
    students = conn.execute(
        "SELECT COUNT(*) FROM student WHERE room_id = ?",
        (room_id,)
    ).fetchone()[0]

    if students > 0:
        flash("Cannot delete room. Students are allocated.", "danger")
        conn.close()
        return redirect('/view_rooms')

    conn.execute("DELETE FROM room WHERE id = ?", (room_id,))
    conn.commit()
    conn.close()

    flash("Room deleted successfully!", "danger")
    return redirect('/view_rooms')

# ===============================
# MESS MANAGEMENT – ADMIN SIDE
# ===============================

@app.route('/mess_dashboard')
def mess_dashboard():
    if not admin_required():
        return redirect('/')

    conn = get_db_connection()
    menus = conn.execute(
        "SELECT * FROM mess_menu ORDER BY id ASC"
    ).fetchall()
    conn.close()

    return render_template('mess_dashboard.html', menus=menus)


@app.route('/add_mess', methods=['GET', 'POST'])
def add_mess():
    if not admin_required():
        return redirect('/')

    if request.method == 'POST':
        day = request.form['day']
        breakfast = request.form['breakfast']
        lunch = request.form['lunch']
        dinner = request.form['dinner']
        is_special = 1 if request.form.get('is_special') else 0

        conn = get_db_connection()

        # 🔒 Check if day already exists
        existing_day = conn.execute(
            "SELECT id FROM mess_menu WHERE day = ?",
            (day,)
        ).fetchone()

        if existing_day:
            conn.close()
            flash(f"{day} menu already exists!", "danger")
            return redirect('/add_mess')

        # ✅ Insert only if not exists
        conn.execute("""
            INSERT INTO mess_menu (day, breakfast, lunch, dinner, is_special)
            VALUES (?, ?, ?, ?, ?)
        """, (day, breakfast, lunch, dinner, is_special))

        conn.commit()
        conn.close()

        flash("Mess menu added successfully!", "success")
        return redirect('/mess_dashboard')

    return render_template('add_mess.html')



@app.route('/edit_mess/<int:id>', methods=['GET', 'POST'])
def edit_mess(id):
    if not admin_required():
        return redirect('/')

    conn = get_db_connection()
    menu = conn.execute(
        "SELECT * FROM mess_menu WHERE id = ?",
        (id,)
    ).fetchone()

    if request.method == 'POST':
        breakfast = request.form['breakfast']
        lunch = request.form['lunch']
        dinner = request.form['dinner']
        is_special = 1 if request.form.get('is_special') else 0

        conn.execute("""
            UPDATE mess_menu
            SET breakfast=?, lunch=?, dinner=?, is_special=?
            WHERE id=?
        """, (breakfast, lunch, dinner, is_special, id))
        conn.commit()
        conn.close()

        flash("Mess menu updated successfully!", "success")
        return redirect('/mess_dashboard')

    conn.close()
    return render_template('edit_mess.html', menu=menu)


@app.route('/delete_mess/<int:id>')
def delete_mess(id):
    if not admin_required():
        return redirect('/')

    conn = get_db_connection()
    conn.execute("DELETE FROM mess_menu WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    flash("Mess menu deleted successfully!", "danger")
    return redirect('/mess_dashboard')


@app.route('/add_fee/<int:student_id>', methods=['GET', 'POST'])
def add_fee(student_id):
    if not admin_required():
        return redirect('/')
    conn = get_db_connection()

    student = conn.execute(
        'SELECT * FROM student WHERE id = ?',
        (student_id,)
    ).fetchone()

    if request.method == 'POST':
        month = request.form['month']
        year = request.form['year']
        amount = request.form['amount']

        conn.execute(
            '''
            INSERT INTO fees (student_id, month, year, amount, status)
            VALUES (?, ?, ?, ?, ?)
            ''',
            (student_id, month, year, amount, 'Pending')
        )
        conn.commit()
        conn.close()

        return redirect(url_for('view_students'))

    conn.close()
    return render_template('add_fee.html', student=student)

@app.route('/fee_history/<int:student_id>')
def fee_history(student_id):
    if not admin_required():
        return redirect('/')
    conn = get_db_connection()

    student = conn.execute(
        'SELECT * FROM student WHERE id = ?',
        (student_id,)
    ).fetchone()

    fees = conn.execute(
        '''
        SELECT * FROM fees
        WHERE student_id = ?
        ORDER BY year DESC
        ''',
        (student_id,)
    ).fetchall()

    conn.close()
    return render_template(
        "fee_history.html",
        fees=fees,
        student=student,
        is_admin=True   # ONLY in admin route
    )


from datetime import date

@app.route('/mark_fee_paid/<int:fee_id>')
def mark_fee_paid(fee_id):
    if not admin_required():
        return redirect('/')
    conn = get_db_connection()

    today = date.today().strftime('%Y-%m-%d')

    conn.execute(
        '''
        UPDATE fees
        SET status = ?, paid_on = ?
        WHERE id = ?
        ''',
        ('Paid', today, fee_id)
    )
    conn.commit()
    conn.close()

    return redirect(request.referrer)

@app.route('/fee_receipt/<int:fee_id>')
def fee_receipt(fee_id):
    if session.get('role') not in ['admin', 'student']:
        return redirect('/login')

    conn = get_db_connection()

    fee = conn.execute(
        """
        SELECT fees.*, student.name, student.register_number,
               room.room_number
        FROM fees
        JOIN student ON fees.student_id = student.id
        LEFT JOIN room ON student.room_id = room.id
        WHERE fees.id = ?
        """,
        (fee_id,)
    ).fetchone()

    payment = conn.execute(
        """
        SELECT * FROM payments
        WHERE student_id = ?
        ORDER BY payment_date DESC
        LIMIT 1
        """,
        (fee['student_id'],)
    ).fetchone()

    conn.close()

    if not fee or fee['status'] != 'Paid':
        return "Receipt available only for paid fees"

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    # ===== HEADER =====
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawCentredString(width / 2, height - 50, "HOSTEL MITRA")
    pdf.setFont("Helvetica", 12)
    pdf.drawCentredString(width / 2, height - 75, "Hostel Fee Payment Receipt")

    pdf.line(50, height - 90, width - 50, height - 90)

    # ===== STUDENT DETAILS =====
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, height - 130, "Student Details")

    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, height - 155, f"Name: {fee['name']}")
    pdf.drawString(50, height - 175, f"Register No: {fee['register_number']}")
    pdf.drawString(50, height - 195, f"Room No: {fee['room_number']}")

    # ===== PAYMENT DETAILS =====
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, height - 235, "Payment Details")

    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, height - 260, f"Month: {fee['month']} {fee['year']}")
    pdf.drawString(50, height - 280, f"Amount Paid: ₹{fee['amount']}")
    pdf.drawString(50, height - 300, f"Payment Mode: {payment['payment_mode']}")
    pdf.drawString(50, height - 320, f"Transaction ID: {payment['transaction_id']}")
    pdf.drawString(50, height - 340, f"Payment Date: {payment['payment_date']}")

    # ===== STATUS =====
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, height - 380, "Payment Status: PAID")

    # ===== FOOTER =====
    pdf.setFont("Helvetica-Oblique", 10)
    pdf.drawString(
        50,
        80,
        "This is a system-generated receipt. No signature required."
    )

    pdf.showPage()
    pdf.save()

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"Hostel_Fee_Receipt_{fee['month']}.pdf",
        mimetype='application/pdf'
    )


@app.route('/student_dashboard/<int:student_id>')
def student_dashboard(student_id):
    # 🔐 PROTECT STUDENT DASHBOARD
    if 'role' not in session or session['role'] != 'student':
        return redirect('/')
    conn = get_db_connection()

    student = conn.execute(
        'SELECT * FROM student WHERE id = ?',
        (student_id,)
    ).fetchone()

    room = None
    if student['room_id']:
        room = conn.execute(
            'SELECT * FROM room WHERE id = ?',
            (student['room_id'],)
        ).fetchone()

    fees = conn.execute(
        'SELECT * FROM fees WHERE student_id = ?',
        (student_id,)
    ).fetchall()

    paid_fees = sum(fee['amount'] for fee in fees if fee['status'] == 'Paid')

    total_fees = TOTAL_HOSTEL_FEE
    pending_fees = TOTAL_HOSTEL_FEE - paid_fees


    conn.close()

    return render_template(
        'student_dashboard.html',
        student=student,
        room=room,
        fees=fees,
        total_fees=total_fees,
        paid_fees=paid_fees,
        pending_fees=pending_fees
    )

@app.route('/my_fees')
def my_fees():
    if session.get('role') != 'student':
        return redirect('/login')

    student_id = session.get('student_id')

    conn = get_db_connection()
    fees = conn.execute(
        "SELECT * FROM fees WHERE student_id = ?",
        (student_id,)
    ).fetchall()
    conn.close()

    paid_amount = sum(fee['amount'] for fee in fees if fee['status'] == 'Paid')
    pending_amount = TOTAL_HOSTEL_FEE - paid_amount

    return render_template(
        'my_fees.html',
        fees=fees,
        paid_amount=paid_amount,
        pending_amount=pending_amount
    )

@app.route('/admin/delete_fee/<int:fee_id>', methods=['POST'])
def admin_delete_fee(fee_id):
    # OPTIONAL: add admin check if you already have session-based auth
    # if session.get('role') != 'admin':
    #     return redirect('/login')

    conn = get_db_connection()

    # Get student_id BEFORE deleting (for redirect)
    fee = conn.execute(
        "SELECT student_id FROM fees WHERE id = ?",
        (fee_id,)
    ).fetchone()

    if fee:
        conn.execute(
            "DELETE FROM fees WHERE id = ?",
            (fee_id,)
        )
        conn.commit()

    conn.close()

    # Redirect back to fee history page
    return redirect(f"/fee_history/{fee['student_id']}")


@app.route('/', methods=['GET', 'POST'])
def login():

    # 🔐 If already logged in, redirect properly
    if 'role' in session:
        if session['role'] == 'admin':
            return redirect('/home')
        elif session['role'] == 'student':
            return redirect(f"/student_dashboard/{session['student_id']}")
    if request.method == 'POST':
        role = request.form['role']
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()

        if role == 'admin':
            admin = conn.execute(
                'SELECT * FROM admin WHERE username=? AND password=?',
                (username, password)
            ).fetchone()

            if admin:
                session['role'] = 'admin'
                return redirect('/students')

        else:  # student
            student = conn.execute(
                'SELECT * FROM student WHERE register_number=? AND password=?',
                (username, password)
            ).fetchone()

            if student:
                session['role'] = 'student'
                session['student_id'] = student['id']
                return redirect(f"/student_dashboard/{student['id']}")

        conn.close()
        return "Invalid login credentials"

    return render_template('login.html')

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        role = request.form['role']
        username = request.form['username']
        new_password = request.form['new_password']

        conn = get_db_connection()

        if role == 'admin':
            user = conn.execute(
                "SELECT * FROM admin WHERE username=?",
                (username,)
            ).fetchone()

            if user:
                conn.execute(
                    "UPDATE admin SET password=? WHERE username=?",
                    (new_password, username)
                )

        elif role == 'student':
            user = conn.execute(
                "SELECT * FROM student WHERE register_number=?",
                (username,)
            ).fetchone()

            if user:
                conn.execute(
                    "UPDATE student SET password=? WHERE register_number=?",
                    (new_password, username)
                )

        conn.commit()
        conn.close()

        flash("Password updated successfully", "success")
        return redirect('/')

    return render_template('forgot_password.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

@app.route('/add_notice', methods=['GET', 'POST'])
def add_notice():
    if session.get('role') != 'admin':
        return redirect('/login')

    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']

        conn = sqlite3.connect('database.db')
        conn.execute(
            "INSERT INTO notices (title, content) VALUES (?, ?)",
            (title, content)
        )
        conn.commit()
        conn.close()
        flash("Notice added successfully!", "success")
        return redirect('/view_notices')

    return render_template('add_notice.html')

@app.route('/view_notices')
def view_notices():
    if 'role' not in session:
        flash("Notice added successfully!", "success")
        return redirect('/view_notices')
    

    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    notices = conn.execute(
        "SELECT * FROM notices ORDER BY created_at DESC"
    ).fetchall()
    conn.close()

    return render_template('view_notices.html', notices=notices)

@app.route('/delete_notice/<int:id>')
def delete_notice(id):
    if session.get('role') != 'admin':
        
        return redirect('/login')

    conn = sqlite3.connect('database.db')
    conn.execute("DELETE FROM notices WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    flash("Notice deleted successfully!", "danger")
    return redirect('/view_notices')

@app.route('/add_complaint', methods=['GET', 'POST'])
def add_complaint():
    if session.get('role') != 'student':
        return redirect('/login')

    if request.method == 'POST':
        category = request.form['category']
        description = request.form['description']
        student_id = session.get('student_id')

        conn = sqlite3.connect('database.db')
        conn.execute(
            "INSERT INTO complaints (student_id, category, description) VALUES (?, ?, ?)",
            (student_id, category, description)
        )
        conn.commit()
        conn.close()

        return redirect('/view_complaints')

    return render_template('add_complaint.html')

@app.route('/view_complaints')
def view_complaints():
    if session.get('role') != 'student':
        return redirect('/login')

    student_id = session.get('student_id')

    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    complaints = conn.execute(
        """
        SELECT * FROM complaints
        WHERE student_id = ?
          AND is_deleted = 0
        ORDER BY created_at DESC
        """,
        (student_id,)
    ).fetchall()
    conn.close()

    return render_template('view_complaints.html', complaints=complaints)

@app.route('/manage_complaints')
def manage_complaints():
    if session.get('role') != 'admin':
        return redirect('/login')

    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    complaints = conn.execute(
        """
        SELECT * FROM complaints
        WHERE is_deleted = 0
        ORDER BY created_at DESC
        """
    ).fetchall()
    conn.close()

    return render_template('manage_complaints.html', complaints=complaints)

@app.route('/update_complaint/<int:id>', methods=['POST'])
def update_complaint(id):
    if session.get('role') != 'admin':
        
        return redirect('/login')

    status = request.form['status']
    remark = request.form['admin_remark']

    conn = sqlite3.connect('database.db')
    conn.execute(
        "UPDATE complaints SET status=?, admin_remark=? WHERE id=?",
        (status, remark, id)
    )
    conn.commit()
    conn.close()
    flash("Complaint updated successfully!", "success")
    return redirect('/manage_complaints')

@app.route('/delete_complaint/<int:id>', methods=['POST'])
def delete_complaint(id):
    if session.get('role') != 'admin':
        return redirect('/login')

    conn = get_db_connection()
    conn.execute(
        "UPDATE complaints SET is_deleted = 1 WHERE id = ?",
        (id,)
    )
    conn.commit()
    conn.close()

    flash("Complaint removed (soft delete)", "success")
    return redirect('/manage_complaints')

@app.route('/apply_leave', methods=['GET', 'POST'])
def apply_leave():
    if session.get('role') != 'student':
        return redirect('/login')

    if request.method == 'POST':
        from_date = request.form['from_date']
        to_date = request.form['to_date']
        reason = request.form['reason']
        student_id = session.get('student_id')

        conn = sqlite3.connect('database.db')
        conn.execute(
            "INSERT INTO leaves (student_id, from_date, to_date, reason) VALUES (?, ?, ?, ?)",
            (student_id, from_date, to_date, reason)
        )
        conn.commit()
        conn.close()

        return redirect('/my_leaves')

    return render_template('apply_leave.html')

@app.route('/my_leaves')
def my_leaves():
    if session.get('role') != 'student':
        return redirect('/login')

    student_id = session.get('student_id')

    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    leaves = conn.execute(
        """
        SELECT * FROM leaves
        WHERE student_id = ?
          AND is_deleted = 0
        ORDER BY applied_on DESC
        """,
        (student_id,)
    ).fetchall()
    conn.close()

    return render_template('my_leaves.html', leaves=leaves)

@app.route('/manage_leaves')
def manage_leaves():
    if session.get('role') != 'admin':
        return redirect('/login')

    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    leaves = conn.execute(
        """
        SELECT * FROM leaves
        WHERE is_deleted = 0
        ORDER BY applied_on DESC
        """
    ).fetchall()
    conn.close()

    return render_template('manage_leaves.html', leaves=leaves)

@app.route('/update_leave/<int:id>', methods=['POST'])
def update_leave(id):
    if session.get('role') != 'admin':
        
        return redirect('/login')

    status = request.form['status']

    conn = sqlite3.connect('database.db')
    conn.execute(
        "UPDATE leaves SET status=? WHERE id=?",
        (status, id)
    )
    conn.commit()
    conn.close()
    flash("Leave status updated!", "success")
    return redirect('/manage_leaves')

@app.route('/delete_leave/<int:id>', methods=['POST'])
def delete_leave(id):
    if session.get('role') != 'admin':
        return redirect('/login')

    conn = get_db_connection()
    conn.execute(
        "UPDATE leaves SET is_deleted = 1 WHERE id = ?",
        (id,)
    )
    conn.commit()
    conn.close()

    flash("Leave request removed (soft delete)", "success")
    return redirect('/manage_leaves')

from datetime import datetime

@app.route('/student_mess')
def student_mess():
    if session.get('role') != 'student':
        return redirect('/login')

    conn = get_db_connection()
    menus = conn.execute(
        "SELECT * FROM mess_menu ORDER BY id"
    ).fetchall()
    conn.close()

    today = datetime.now().strftime("%A")  # Monday, Tuesday, etc.

    return render_template(
        'student_mess.html',
        menus=menus,
        today=today
    )

import uuid
from datetime import datetime

@app.route('/pay_fee/<int:fee_id>', methods=['GET', 'POST'])
def pay_fee(fee_id):
    if session.get('role') != 'student':
        return redirect('/login')

    conn = get_db_connection()
    fee = conn.execute(
        "SELECT * FROM fees WHERE id = ?",
        (fee_id,)
    ).fetchone()

    if request.method == 'POST':
        payment_mode = request.form['payment_mode']
        transaction_id = str(uuid.uuid4())[:8]

        conn.execute(
            """
            INSERT INTO payments
            (student_id, fee_id, transaction_id, amount, payment_mode, payment_status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                session['student_id'],
                fee_id,
                transaction_id,
                fee['amount'],
                payment_mode,
                'Success'
            )
        )

        conn.execute(
            "UPDATE fees SET status = 'Paid' WHERE id = ?",
            (fee_id,)
        )

        conn.commit()
        conn.close()

        flash("Payment successful!", "success")
        return redirect('/my_fees')

    conn.close()
    return render_template('pay_fee.html', fee=fee)

@app.route('/view_payments')
def view_payments():
    if session.get('role') != 'admin':
        return redirect('/login')

    student_id = request.args.get('student_id')
    month = request.args.get('month')

    query = """
        SELECT payments.*
        FROM payments
        LEFT JOIN fees ON payments.student_id = fees.student_id
        WHERE 1=1
    """
    params = []

    if student_id:
        query += " AND payments.student_id = ?"
        params.append(student_id)

    if month:
        query += " AND fees.month = ?"
        params.append(month)

    query += " ORDER BY payments.payment_date DESC"

    conn = get_db_connection()
    payments = conn.execute(query, params).fetchall()

    # For month dropdown
    months = conn.execute(
        "SELECT DISTINCT month FROM fees ORDER BY month"
    ).fetchall()

    conn.close()

    month_list = [m['month'] for m in months if m['month']]

    return render_template(
        'view_payments.html',
        payments=payments,
        months=month_list
    )


@app.route('/pay_pending_fee', methods=['GET', 'POST'])
def pay_pending_fee():
    if session.get('role') != 'student':
        return redirect('/login')

    conn = get_db_connection()

    # Calculate paid & pending
    fees = conn.execute(
        "SELECT * FROM fees WHERE student_id = ? AND status = 'Paid'",
        (session['student_id'],)
    ).fetchall()

    paid_amount = sum(fee['amount'] for fee in fees)
    pending_amount = TOTAL_HOSTEL_FEE - paid_amount

    if request.method == 'POST':
        payment_mode = request.form['payment_mode']
        amount = int(request.form['amount'])
        month = request.form['month']
        transaction_id = str(uuid.uuid4())[:8]

        if amount <= 0 or amount > pending_amount:
            conn.close()
            flash("Invalid payment amount", "danger")
            return redirect('/pay_pending_fee')

        # Insert into payments
        conn.execute(
            """
            INSERT INTO payments
            (student_id, fee_id, transaction_id, amount, payment_mode, payment_status)
            VALUES (?, NULL, ?, ?, ?, ?)
            """,
            (
                session['student_id'],
                transaction_id,
                amount,
                payment_mode,
                'Success'
            )
        )

        # Insert into fees (month-wise)
        conn.execute(
            """
            INSERT INTO fees (student_id, month, year, amount, status)
            VALUES (?, ?, strftime('%Y','now'), ?, 'Paid')
            """,
            (
                session['student_id'],
                month,
                amount
            )
        )

        conn.commit()
        conn.close()

        flash(f"₹{amount} paid successfully for {month}", "success")
        return redirect('/my_fees')

    # 👇 THIS RETURN WAS MISSING / BROKEN (CAUSE OF ERROR)
    conn.close()
    return render_template(
        'pay_fee.html',
        fee={'amount': pending_amount}
    )

@app.route('/reverse_payment/<int:payment_id>')
def reverse_payment(payment_id):
    if session.get('role') != 'admin':
        return redirect('/login')

    conn = get_db_connection()

    # Get payment details
    payment = conn.execute(
        "SELECT * FROM payments WHERE id = ?",
        (payment_id,)
    ).fetchone()

    if not payment:
        conn.close()
        flash("Payment not found", "danger")
        return redirect('/view_payments')

    if payment['payment_status'] != 'Success':
        conn.close()
        flash("Only successful payments can be reversed", "warning")
        return redirect('/view_payments')

    # Delete corresponding fee record (month-wise)
    conn.execute(
        """
        DELETE FROM fees
        WHERE student_id = ?
          AND amount = ?
          AND status = 'Paid'
        """,
        (payment['student_id'], payment['amount'])
    )

    # Delete payment record
    conn.execute(
        "DELETE FROM payments WHERE id = ?",
        (payment_id,)
    )

    conn.commit()
    conn.close()

    flash("Payment reversed successfully", "success")
    return redirect('/view_payments')


if __name__ == "__main__":
    create_student_table()
    create_room_table()
    create_mess_table()
    app.run(debug=True)


