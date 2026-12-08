import sqlite3
from flask import Flask, render_template, request, render_template_string, redirect

app = Flask(__name__)

departments = ['General', 'Cardiology', 'Orthopedic', 'Dental']


def get_db():
    conn = sqlite3.connect('hospital.db')
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            age TEXT,
            phone TEXT,
            department TEXT,
            date TEXT,
            token INTEGER
        )
    """)
    conn.commit()
    conn.close()


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/book', methods=['POST'])
def book():
    name = request.form.get('name')
    age = request.form.get('age')
    phone = request.form.get('phone')
    department = request.form.get('department')
    date = request.form.get('date')

    conn = get_db()

    row = conn.execute(
        'SELECT COALESCE(MAX(token), 0) + 1 FROM appointments WHERE department = ?',
        (department,)
    ).fetchone()

    token = row[0]
    waiting_time = (token - 1) * 10
    people_ahead = token - 1

    conn.execute("""
        INSERT INTO appointments
        (name, age, phone, department, date, token)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (name, age, phone, department, date, token))

    conn.commit()
    conn.close()

    return render_template_string("""
    <h1>Appointment Successful!</h1>
    <h2>Welcome {{ name }}</h2>
    <h2>Token Number: {{ token }}</h2>
    <p>Department: {{ department }}</p>
    <p>Date: {{ date }}</p>
    <p>Estimated Waiting Time: {{ waiting_time }} minutes</p>
    <p>People Ahead: {{ people_ahead }}</p>
    <a href="/status">View Live Queue Status</a><br><br>
    <a href="/">Go Home</a>
    """,
    name=name,
    token=token,
    department=department,
    date=date,
    waiting_time=waiting_time,
    people_ahead=people_ahead)


@app.route('/status')
def status():
    conn = get_db()

    appointments = conn.execute(
        'SELECT * FROM appointments ORDER BY id'
    ).fetchall()

    conn.close()

    return render_template_string("""
    <h1>Department-wise Live Queue Status</h1>

    {% for dept in departments %}
        <h2>{{ dept }}</h2>

        {% for p in appointments %}
            {% if p['department'] == dept %}
                <p>{{ p['name'] }} - Token {{ p['token'] }}</p>
                <p>Date: {{ p['date'] }}</p>
                <hr>
            {% endif %}
        {% endfor %}
    {% endfor %}

    <a href="/status">Refresh Queue</a><br><br>
    <a href="/">Go Home</a>
<script>
setTimeout(function() {
    location.reload();
}, 10000);
</script>
    """, appointments=appointments, departments=departments)


@app.route('/delete/<int:patient_id>', methods=['POST'])
def delete(patient_id):
    conn = get_db()

    conn.execute(
        'DELETE FROM appointments WHERE id = ?',
        (patient_id,)
    )

    conn.commit()
    conn.close()

    return redirect('/admin')


@app.route('/admin')
def admin():
    search = request.args.get('search', '').strip()

    conn = get_db()

    appointments = conn.execute(
        'SELECT * FROM appointments WHERE name LIKE ? ORDER BY id',
        ('%' + search + '%',)
    ).fetchall()

    total = conn.execute(
        'SELECT COUNT(*) FROM appointments'
    ).fetchone()[0]

    counts = {}

    for dept in departments:
        counts[dept] = conn.execute(
            'SELECT COUNT(*) FROM appointments WHERE department = ?',
            (dept,)
        ).fetchone()[0]

    conn.close()

    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Admin Dashboard</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">

        <style>
            * { box-sizing: border-box; }

            body {
                margin: 0;
                font-family: Arial, sans-serif;
                background: #f1f5f9;
                color: #1e293b;
            }

            header {
                background: #075985;
                color: white;
                padding: 25px 6%;
            }

            .container {
                max-width: 1150px;
                margin: 30px auto;
                padding: 0 18px;
            }

            .cards {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
                gap: 18px;
                margin-bottom: 28px;
            }

            .card, .section {
                background: white;
                padding: 22px;
                border-radius: 12px;
                margin-bottom: 20px;
                box-shadow: 0 3px 12px #0000000d;
            }

            .card {
                border-left: 5px solid #0284c7;
            }

            .card h2 {
                color: #075985;
            }

            input {
                padding: 12px;
                border: 1px solid #cbd5e1;
                border-radius: 7px;
            }

            button, .show-all {
                padding: 12px 20px;
                border: none;
                border-radius: 7px;
                background: #0284c7;
                color: white;
                cursor: pointer;
                text-decoration: none;
            }

            .show-all { background: #475569; }
            .delete-btn { background: #dc2626; }

            .table-wrap { overflow-x: auto; }

            table {
                width: 100%;
                border-collapse: collapse;
                min-width: 700px;
            }

            th, td {
                padding: 14px;
                text-align: left;
                border-bottom: 1px solid #e2e8f0;
            }

            th {
                background: #e0f2fe;
                color: #075985;
            }

            .home-link {
                display: inline-block;
                margin: 15px 0;
                color: #0369a1;
                text-decoration: none;
            }
        </style>
    </head>

    <body>

        <header>
            <h1>Smart Hospital Queue</h1>
            <p>Admin Dashboard | Manage Hospital Appointments</p>
        </header>

        <div class="container">

            <div class="cards">
                <div class="card">
                    <h3>Total Appointments</h3>
                    <h2>{{ total }}</h2>
                </div>

                {% for dept in departments %}
                <div class="card">
                    <h3>{{ dept }} Patients</h3>
                    <h2>{{ counts[dept] }}</h2>
                </div>
                {% endfor %}
            </div>

            <div class="section">
                <h2>Search Patient</h2>

                <form action="/admin" method="GET">
                    <input type="text" name="search"
                           placeholder="Enter patient name"
                           value="{{ search }}">

                    <button type="submit">Search</button>
                    <a class="show-all" href="/admin">Show All</a>
                </form>
            </div>

            <div class="section">
                <h2>Patient Details</h2>

                {% if appointments %}
                <div class="table-wrap">
                    <table>
                        <tr>
                            <th>Name</th>
                            <th>ID</th>
                            <th>Age</th>
                            <th>Token</th>
                            <th>Department</th>
                            <th>Date</th>
                            <th>Action</th>
                        </tr>

                        {% for p in appointments %}
                        <tr>
                            <td>{{ p['name'] }}</td>
                            <td>{{ p['id']}}</td>
                            <td>{{ p['age'] }}</td>
                            <td>{{ p['token'] }}</td>
                            <td>{{ p['department'] }}</td>
                            <td>{{ p['date'] }}</td>
                            <td>
                                <form action="/delete/{{ p['id'] }}"
                                      method="POST"
                                      onsubmit="return confirm('Delete this appointment?');">
                                    <button class="delete-btn" type="submit">
                                        Delete
                                    </button>
                                </form>
                            </td>
                        </tr>
                        {% endfor %}
                    </table>
                </div>

                {% else %}
                    <p>No patient records found.</p>
                {% endif %}
            </div>

            <a class="home-link" href="/">Go to Home Page</a>

        </div>
    </body>
    </html>
    """,
    appointments=appointments,
    total=total,
    departments=departments,
    counts=counts,
    search=search)


if __name__ == '__main__':
    init_db()
    app.run(debug=True)