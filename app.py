from flask import Flask, render_template, request, redirect, url_for, jsonify, flash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET', 'dev_secret_key')  # change in prod
DB_PATH = 'tasks.db'

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    ''')
    conn.commit()
    conn.close()

@app.route('/')
def index():
    conn = get_db_connection()
    tasks = conn.execute('SELECT * FROM tasks ORDER BY created_at DESC').fetchall()
    conn.close()
    return render_template('index.html', tasks=tasks)

# Add task
@app.route('/add', methods=['POST'])
def add_task():
    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()
    if not title:
        flash('Task title is required.', 'error')
        return redirect(url_for('index'))
    conn = get_db_connection()
    conn.execute('INSERT INTO tasks (title, description, status) VALUES (?, ?, ?)',
                 (title, description, 'pending'))
    conn.commit()
    conn.close()
    flash('Task added.', 'success')
    return redirect(url_for('index'))

# Mark complete / toggle
@app.route('/toggle/<int:task_id>')
def toggle_task(task_id):
    conn = get_db_connection()
    cur = conn.execute('SELECT status FROM tasks WHERE id=?', (task_id,))
    row = cur.fetchone()
    if row:
        new_status = 'completed' if row['status'] == 'pending' else 'pending'
        conn.execute('UPDATE tasks SET status=? WHERE id=?', (new_status, task_id))
        conn.commit()
        flash('Task updated.', 'success')
    conn.close()
    return redirect(url_for('index'))

# Delete
@app.route('/delete/<int:task_id>')
def delete_task(task_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM tasks WHERE id=?', (task_id,))
    conn.commit()
    conn.close()
    flash('Task deleted.', 'success')
    return redirect(url_for('index'))

# Edit (show form & submit)
@app.route('/edit/<int:task_id>', methods=['GET', 'POST'])
def edit_task(task_id):
    conn = get_db_connection()
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        if not title:
            flash('Title required.', 'error')
            return redirect(url_for('edit_task', task_id=task_id))
        conn.execute('UPDATE tasks SET title=?, description=? WHERE id=?',
                     (title, description, task_id))
        conn.commit()
        conn.close()
        flash('Task updated.', 'success')
        return redirect(url_for('index'))
    else:
        task = conn.execute('SELECT * FROM tasks WHERE id=?', (task_id,)).fetchone()
        conn.close()
        if task is None:
            flash('Task not found.', 'error')
            return redirect(url_for('index'))
        return render_template('edit.html', task=task)

# Optional: simple JSON API endpoints
@app.route('/api/tasks', methods=['GET'])
def api_get_tasks():
    conn = get_db_connection()
    tasks = conn.execute('SELECT * FROM tasks ORDER BY created_at DESC').fetchall()
    conn.close()
    return jsonify([dict(t) for t in tasks])

@app.route('/api/tasks', methods=['POST'])
def api_add_task():
    data = request.get_json() or {}
    title = data.get('title', '').strip()
    if not title:
        return jsonify({'error': 'title required'}), 400
    description = data.get('description', '')
    conn = get_db_connection()
    cur = conn.execute('INSERT INTO tasks (title, description) VALUES (?, ?)', (title, description))
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return jsonify({'id': new_id, 'title': title, 'description': description}), 201

if __name__ == '__main__':
    init_db()
    app.run(debug=True)

