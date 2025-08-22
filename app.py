from flask import Flask, request, render_template, redirect, url_for, session
import mysql.connector
import os
from dotenv import load_dotenv

# Încarcă variabilele din fișierul .env
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY')

def get_connection():
    return mysql.connector.connect(
        host=os.getenv('DB_HOST'),
        user=os.getenv('DB_USER'),
        password=os.getenv('DB_PASSWORD'),
        database=os.getenv('DB_NAME')
    )
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/prima_zi')
def prima_zi():
    return render_template('prima_zi.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/inscrieri')
def formular():
    return render_template('inscrieri.html')

@app.route('/true')
def succes():
    return render_template('true.html')

@app.route('/signup')
def signup():
    return render_template('signup.html')

@app.route('/student')
def student():
    return render_template('student.html')

@app.route('/inscrie', methods=['POST'])
def inscrie():
    nume = request.form['nume']
    prenume = request.form['prenume']
    email = request.form['email']

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

 
    cursor.execute("SELECT * FROM inscrieri WHERE email = %s", (email,))
    existent = cursor.fetchone()

    if existent:
        cursor.close()
        conn.close()
        return render_template('inscriere.html', mesaj="⚠️ Acest email este deja înregistrat.")

    
    cursor.execute(
        "INSERT INTO inscrieri (nume, prenume, email) VALUES (%s, %s, %s)",
        (nume, prenume, email)
    )
    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for('succes'))


@app.route('/autentificarestudent', methods=['POST'])
def autentificarestudent():
    nume = request.form['nume'].strip().lower()
    prenume = request.form['prenume'].strip().lower()
    email = request.form['email'].strip().lower()

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT * FROM inscrieri WHERE LOWER(nume) = %s AND LOWER(prenume) = %s AND LOWER(email) = %s",
        (nume, prenume, email)
    )
    student = cursor.fetchone()
    cursor.close()
    conn.close()

    if student:
        session['student'] = {
            'nume': student['nume'],
            'prenume': student['prenume'],
            'email': student['email']
        }
        return redirect(url_for('cont_student'))
    else:
        eroare = "Datele introduse nu sunt înregistrate în sistem."
        return render_template('student.html', eroare=eroare)

@app.route('/cont_student')
def cont_student():
    if 'student' not in session:
        return redirect(url_for('student'))

    email_student = session['student']['email']
    nume = session['student']['nume']
    prenume = session['student']['prenume']

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT mesaj, expeditor, data FROM mesaje WHERE email_student = %s ORDER BY data DESC", (email_student,))
    mesaje = cursor.fetchall()

    cursor.execute("SELECT nume, prenume, email FROM profesori")
    profesori = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('cont_student.html',
                           nume=nume,
                           prenume=prenume,
                           mesaje=mesaje,
                           profesori=profesori)

@app.route('/logout')
def logout():
    session.pop('student', None)
    session.pop('profesor', None)
    session.pop('student_email', None)
    session.pop('profesor_email', None)
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'student' in session:
        nume = session['student']['nume']
        prenume = session['student']['prenume']
        return render_template('dashboard.html', nume=nume, prenume=prenume)
    else:
        return redirect(url_for('student'))

@app.route('/profesor', methods=['GET', 'POST'])
def profesor():
    if request.method == 'POST':
        nume = request.form['nume'].strip().lower()
        prenume = request.form['prenume'].strip().lower()
        email = request.form['email'].strip().lower()
        parola = request.form['parola'].strip()

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM profesori WHERE LOWER(nume) = %s AND LOWER(prenume) = %s AND LOWER(email) = %s AND LOWER(parola) = %s",
            (nume, prenume, email, parola)
        )
        profesor = cursor.fetchone()
        cursor.close()
        conn.close()

        if profesor:
            session['profesor'] = {
                'nume': profesor['nume'],
                'prenume': profesor['prenume'],
                'email': profesor['email']
            }
            return redirect(url_for('dashboard_profesor'))
        else:
            eroare = "Datele introduse nu sunt înregistrate în sistem."
            return render_template('profesor.html', eroare=eroare)

    return render_template('profesor.html')

@app.route('/dashboard_profesor')
def dashboard_profesor():
    if 'profesor' not in session:
        return redirect(url_for('profesor'))

    email_profesor = session['profesor']['email']
    nume = session['profesor']['nume']

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT nume, prenume, email FROM inscrieri")
    studenti = cursor.fetchall()

    cursor.execute("SELECT nume_student, prenume_student, mesaj, data FROM mesaje_studenti WHERE email_profesor = %s ORDER BY data DESC", (email_profesor,))
    mesaje_studenti = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('dashboard_profesor.html',
                           nume=nume,
                           studenti=studenti,
                           mesaje_studenti=mesaje_studenti)

@app.route('/trimite_mesaj', methods=['POST'])
def trimite_mesaj():
    if 'profesor' not in session:
        return redirect(url_for('profesor'))

    email_destinatar = request.form['email_destinatar']
    mesaj = request.form['mesaj']
    expeditor = session['profesor']['nume']

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("INSERT INTO mesaje (email_student, mesaj, expeditor) VALUES (%s, %s, %s)",
                   (email_destinatar, mesaj, expeditor))
    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for('dashboard_profesor'))

@app.route('/mesaj_catre_profesor', methods=['POST'])
def mesaj_catre_profesor():
    if 'student' not in session:
        return redirect(url_for('cont_student'))

    nume_student = session['student']['nume']
    prenume_student = session['student']['prenume']
    mesaj = request.form['mesaj']
    email_profesor = request.form['email_profesor']

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "INSERT INTO mesaje_studenti (nume_student, prenume_student, mesaj, email_profesor) VALUES (%s, %s, %s, %s)",
        (nume_student, prenume_student, mesaj, email_profesor)
    )
    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for('cont_student'))

if __name__ == '__main__':
    app.run(debug=True)
