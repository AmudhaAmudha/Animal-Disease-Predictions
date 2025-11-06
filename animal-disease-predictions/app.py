from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import pymysql
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import timedelta
import os
import json

# Load DB config from environment variables (or set defaults here for dev)
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_USER = os.getenv('DB_USER', 'root')
DB_PASS = os.getenv('DB_PASS', '')
DB_NAME = os.getenv('DB_NAME', 'animal_disease_db')

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET', 'dev-secret-key')
app.permanent_session_lifetime = timedelta(days=7)

# Simple helper to get DB connection (you can replace with a pool in production)
def get_db_conn():
    return pymysql.connect(host=DB_HOST,
                           user=DB_USER,
                           password=DB_PASS,
                           db=DB_NAME,
                           charset='utf8mb4',
                           cursorclass=pymysql.cursors.DictCursor,
                           autocommit=True)

# ----- Routes -----
@app.route('/')
def home():
    if 'user' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        pw_hash = generate_password_hash(password)
        conn = get_db_conn()
        try:
            with conn.cursor() as cur:
                sql = "INSERT INTO users (name, email, password_hash) VALUES (%s,%s,%s)"
                cur.execute(sql, (name, email, pw_hash))
                user_id = cur.lastrowid
            session.permanent = True
            session['user'] = {'id': user_id, 'name': name, 'email': email}
            return redirect(url_for('dashboard'))
        except pymysql.err.IntegrityError:
            return render_template('signup.html', error='Email already registered')
        finally:
            conn.close()
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        conn = get_db_conn()
        try:
            with conn.cursor() as cur:
                cur.execute('SELECT * FROM users WHERE email=%s', (email,))
                user = cur.fetchone()
                if user and check_password_hash(user['password_hash'], password):
                    session.permanent = True
                    session['user'] = {'id': user['id'], 'name': user['name'], 'email': user['email']}
                    return redirect(url_for('dashboard'))
                else:
                    return render_template('login.html', error='Invalid credentials')
        finally:
            conn.close()
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html', user=session['user'])

# Example predict endpoint — replace the inner logic with a real model later.
@app.route('/api/predict', methods=['POST'])
def api_predict():
    if 'user' not in session:
        return jsonify({'error': 'unauthorized'}), 401
    data = request.json or {}

    # Simple heuristic / mock prediction for demo purposes
    # Suppose input has: temperature, respiratory_rate, appetite_loss (0/1), farm_type
    try:
        temp = float(data.get('temperature', 37.0))
    except Exception:
        temp = 37.0
    try:
        rr = float(data.get('respiratory_rate', 20.0))
    except Exception:
        rr = 20.0
    try:
        appetite = int(data.get('appetite_loss', 0))
    except Exception:
        appetite = 0

    score = 0.0
    if temp > 39.0:
        score += (temp - 39.0) * 2
    if rr > 30:
        score += (rr - 30) * 0.5
    score += appetite * 2

    # map score to risk
    if score >= 5:
        risk = 'High'
        prob = min(0.95, 0.7 + score * 0.05)
    elif score >= 2:
        risk = 'Medium'
        prob = 0.4 + score * 0.1
    else:
        risk = 'Low'
        prob = max(0.05, 0.1 + score * 0.05)

    result = {'risk': risk, 'probability': round(prob, 2), 'score': round(score, 2)}

    # Save to DB
    conn = get_db_conn()
    try:
        with conn.cursor() as cur:
            cur.execute('INSERT INTO predictions (user_id, input_json, result_json) VALUES (%s,%s,%s)',
                        (session['user']['id'], json.dumps(data), json.dumps(result)))
    finally:
        conn.close()

    return jsonify(result)

if __name__ == '__main__':
    app.run(debug=True)
