from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)

from database.db import get_connection
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "careconnect_development_secret_key"


# HOME PAGE
# HOME PAGE
@app.route('/')
def home():
    return render_template(
        'index.html',
        user_name=session.get('user_name')
    )

# Compatibility for templates using url_for('index')
app.add_url_rule(
    '/',
    endpoint='index',
    view_func=home
)

# REGISTER
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        full_name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not full_name or not email or not password:
            flash("Please fill in all fields.", "error")
            return redirect(url_for('register'))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for('register'))

        connection = get_connection()

        if connection is None:
            flash("Database connection failed.", "error")
            return redirect(url_for('register'))

        cursor = None

        try:
            cursor = connection.cursor(dictionary=True)

            cursor.execute(
                "SELECT user_id FROM users WHERE email = %s",
                (email,)
            )

            existing_user = cursor.fetchone()

            if existing_user:
                flash("Email already registered. Please login.", "error")
                return redirect(url_for('login'))

            password_hash = generate_password_hash(password)

            cursor.execute("""
                INSERT INTO users (full_name, email, password_hash)
                VALUES (%s, %s, %s)
            """, (full_name, email, password_hash))

            connection.commit()

            flash("Registration successful! Please login.", "success")
            return redirect(url_for('login'))

        except Exception as error:
            connection.rollback()
            flash(f"Registration failed: {error}", "error")

        finally:
            if cursor:
                cursor.close()
            connection.close()

    return render_template('register.html')


# LOGIN
@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        connection = get_connection()

        if connection is None:
            flash("Database connection failed.", "error")
            return redirect(url_for('login'))

        cursor = None

        try:
            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT user_id, full_name, email, password_hash
                FROM users
                WHERE email = %s
            """, (email,))

            user = cursor.fetchone()

            if user and check_password_hash(
                user['password_hash'], password
            ):

                session['user_id'] = user['user_id']
                session['user_name'] = user['full_name']
                session['user_email'] = user['email']

                flash("Login successful!", "success")

                return redirect(url_for('home'))

            flash("Invalid email or password.", "error")

        except Exception as error:
            flash(f"Login failed: {error}", "error")

        finally:
            if cursor:
                cursor.close()
            connection.close()

    return render_template('login.html')


# LOGOUT
@app.route('/logout')
def logout():

    session.clear()

    flash("You have logged out successfully.", "success")

    return redirect(url_for('home'))


# SYMPTOMS PAGE
@app.route('/symptoms', methods=['GET', 'POST'])
def symptoms():

    result = None

    if request.method == 'POST':

        patient_symptoms = request.form.get('symptoms', '').strip()

        if patient_symptoms:

            result = {
                'category': 'Requires professional review',
                'department': 'General Outpatient Consultation',
                'message': 'Please consult a qualified healthcare professional.'
            }

        else:
            result = {
                'error': 'Please enter your symptoms.'
            }

    return render_template('symptoms.html', result=result)


# DOCTORS PAGE
@app.route('/doctors')
def doctors():

    connection = get_connection()

    if connection is None:
        return "Database connection failed."

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        search = request.args.get('search', '').strip()

        query = """
            SELECT doctors.doctor_id,
                   doctors.doctor_name,
                   doctors.specialization,
                   doctors.qualification,
                   doctors.availability,
                   departments.department_name
            FROM doctors
            JOIN departments
            ON doctors.department_id = departments.department_id
        """

        if search:
            query += """
                WHERE doctors.doctor_name LIKE %s
                OR doctors.specialization LIKE %s
                OR departments.department_name LIKE %s
            """

            search_value = f"%{search}%"

            cursor.execute(
                query,
                (search_value, search_value, search_value)
            )

        else:
            cursor.execute(query)

        doctor_list = cursor.fetchall()

        return render_template(
            'doctors.html',
            doctors=doctor_list
        )

    except Exception as error:
        return f"Error loading doctors: {error}"

    finally:
        if cursor:
            cursor.close()

        connection.close()


# DASHBOARD PAGE
@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')



@app.route('/appointment', methods=['GET', 'POST'])
def appointment():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    connection = get_connection()

    if connection is None:
        return "Database connection failed."

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT doctor_id, doctor_name, specialization
            FROM doctors
        """)

        doctor_list = cursor.fetchall()

        if request.method == 'POST':

            patient_name = request.form.get('patient_name', '').strip()
            email = request.form.get('email', '').strip()
            phone = request.form.get('phone', '').strip()
            doctor_id = request.form.get('doctor_id')
            appointment_date = request.form.get('appointment_date')
            appointment_time = request.form.get('appointment_time')
            reason = request.form.get('reason', '').strip()

            if not all([
                patient_name, email, phone, doctor_id,
                appointment_date, appointment_time, reason
            ]):
                return render_template(
                    'appointment.html',
                    doctors=doctor_list,
                    message="Please complete all fields."
                )

            cursor.execute("""
                INSERT INTO appointments
                (patient_name, email, phone, doctor_id,
                 appointment_date, appointment_time, reason)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                patient_name, email, phone, doctor_id,
                appointment_date, appointment_time, reason
            ))

            connection.commit()

            appointment_id = cursor.lastrowid

            cursor.execute("""
                SELECT a.*, d.doctor_name, d.specialization
                FROM appointments a
                JOIN doctors d ON a.doctor_id = d.doctor_id
                WHERE a.appointment_id = %s
            """, (appointment_id,))

            appointment_details = cursor.fetchone()

            return render_template(
                'appointment_success.html',
                appointment=appointment_details
            )

        return render_template(
            'appointment.html',
            doctors=doctor_list
        )

    except Exception as error:
        connection.rollback()
        return f"Appointment error: {error}"

    finally:
        if cursor:
            cursor.close()

        connection.close()



# APPOINTMENTS PAGE
@app.route('/appointments')
def appointments():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    connection = get_connection()

    if connection is None:
        return "Database connection failed."

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                a.appointment_id,
                a.patient_name,
                a.email,
                a.phone,
                a.appointment_date,
                a.appointment_time,
                a.reason,
                d.doctor_name,
                d.specialization
            FROM appointments a
            JOIN doctors d
                ON a.doctor_id = d.doctor_id
            WHERE a.email = %s
            ORDER BY a.appointment_date DESC
        """, (session['user_email'],))

        appointment_list = cursor.fetchall()

        return render_template(
            'appointments.html',
            appointments=appointment_list
        )

    except Exception as error:
        return f"Error loading appointments: {error}"

    finally:
        if cursor:
            cursor.close()
        connection.close()


# ABOUT PAGE
@app.route('/about')
def about():
    return render_template('about.html')


# CONTACT PAGE
@app.route('/contact', methods=['GET', 'POST'])
def contact():
    return render_template('contact.html')

@app.route('/profile')
def profile():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    connection = get_connection()

    if connection is None:
        return "Database connection failed."

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT user_id, full_name, email FROM users WHERE user_id = %s",
            (session['user_id'],)
        )

        user = cursor.fetchone()

        if user is None:
           return redirect(url_for('home'))

        return render_template('profile.html', user=user)

    finally:
        cursor.close()
        connection.close()
# RUN APPLICATION
# RUN APPLICATION
if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=False
    )