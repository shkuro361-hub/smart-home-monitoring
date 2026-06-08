from flask import Flask, render_template, jsonify, request
import sqlite3
from datetime import datetime
import random

app = Flask(__name__)
DB_NAME = "smart_home.db"

def init_db():
    """Створення реляційних таблиць бази даних відповідно до ER-моделі"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Таблиця IoT пристроїв (аналог таблиці Rooms з методички)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            room TEXT NOT NULL,
            status TEXT DEFAULT 'online'
        )''')
    
    # Таблиця історії телеметрії (аналог таблиці Bookings з методички)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS telemetry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id INTEGER,
            value REAL NOT NULL,
            timestamp DATETIME NOT NULL,
            FOREIGN KEY (device_id) REFERENCES devices (id)
        )''')
    
    # Первинне наповнення системи IoT-сенсорами
    cursor.execute("SELECT COUNT(*) FROM devices")
    if cursor.fetchone()[0] == 0:
        test_devices = [
            ('Клімат-контроль', 'Термометр (°C)', 'Вітальня'),
            ('Датчик вологи', 'Гігрометр (%)', 'Ванна кімната'),
            ('Сенсор безпеки', 'Датчик руху (0/1)', 'Передпокій')
        ]
        cursor.executemany("INSERT INTO devices (name, category, room) VALUES (?, ?, ?)", test_devices)
        
    conn.commit()
    conn.close()

# --- МАРШРУТИ ВЕБ-ІНТЕРФЕЙСУ (UI-routing) ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/devices')
def devices():
    return render_template('devices.html')

@app.route('/monitoring')
def monitoring():
    return render_template('monitoring.html')

# --- REST API ENDPOINTS ---
@app.route('/api/devices', methods=['GET'])
def get_devices():
    """GET /api/devices - Отримання списку пристроїв системи з БД"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, category, room, status FROM devices")
    devices_list = [{"id": r[0], "name": r[1], "category": r[2], "room": r[3], "status": r[4]} for r in cursor.fetchall()]
    conn.close()
    return jsonify(devices_list)

@app.route('/api/telemetry/update', methods=['POST'])
def update_telemetry():
    """POST /api/telemetry/update - Запис транзакції нових показників датчиків у БД"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Імітація генерації даних фізичними IoT-пристроями
    temp = round(random.uniform(19.5, 25.0), 1)
    hum = round(random.uniform(35.0, 60.0), 1)
    motion = random.choice([0.0, 1.0])
    
    # Запис показників у таблицю моніторингу
    cursor.execute("INSERT INTO telemetry (device_id, value, timestamp) VALUES (1, ?, ?)", (temp, now))
    cursor.execute("INSERT INTO telemetry (device_id, value, timestamp) VALUES (2, ?, ?)", (hum, now))
    cursor.execute("INSERT INTO telemetry (device_id, value, timestamp) VALUES (3, ?, ?)", (motion, now))
    
    conn.commit()
    conn.close()
    
    return jsonify({
        "status": "success",
        "timestamp": now,
        "data": {"temperature": temp, "humidity": hum, "motion_alert": motion}
    })

@app.route('/api/telemetry/history', methods=['GET'])
def get_history():
    """GET /api/telemetry/history - Запит логів телеметрії (JOIN-транзакція)"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT t.id, d.name, d.room, t.value, t.timestamp 
        FROM telemetry t 
        JOIN devices d ON t.device_id = d.id 
        ORDER BY t.id DESC LIMIT 15
    ''')
    history = [{"id": r[0], "device": r[1], "room": r[2], "value": r[3], "timestamp": r[4]} for r in cursor.fetchall()]
    conn.close()
    return jsonify(history)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)