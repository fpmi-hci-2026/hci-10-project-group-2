import sqlite3, json, uuid, os
from datetime import datetime, timedelta

DB_PATH = os.environ.get("KVITOK_DB", "kvitok_mock.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT, role TEXT);
CREATE TABLE IF NOT EXISTS stations(id INTEGER PRIMARY KEY, city TEXT, name TEXT);
CREATE TABLE IF NOT EXISTS trips(id INTEGER PRIMARY KEY, from_city TEXT, to_city TEXT, depart_at TEXT,
  carrier TEXT, price REAL, status TEXT DEFAULT 'scheduled');
CREATE TABLE IF NOT EXISTS seats(id INTEGER PRIMARY KEY, trip_id INTEGER, number TEXT, status TEXT DEFAULT 'free');
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, user_id INTEGER, trip_id INTEGER, seat_id INTEGER,
  status TEXT DEFAULT 'created', total REAL, created_at TEXT);
CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY, order_id INTEGER, user_id INTEGER, trip_id INTEGER,
  seat_id INTEGER, qr TEXT UNIQUE, status TEXT DEFAULT 'valid');
CREATE TABLE IF NOT EXISTS refunds(id INTEGER PRIMARY KEY, ticket_id INTEGER, amount REAL, created_at TEXT);
CREATE TABLE IF NOT EXISTS audit_log(id INTEGER PRIMARY KEY, ts TEXT, actor TEXT, action TEXT, args TEXT, result TEXT);
"""

class ServiceError(Exception):
    pass

def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c

def init_db(seed=True):
    c = conn(); c.executescript(SCHEMA)
    if seed and not c.execute("SELECT 1 FROM trips").fetchone():
        base = datetime.now().replace(minute=0, second=0, microsecond=0)
        c.executemany("INSERT INTO users(id,email,role) VALUES(?,?,?)",
            [(1,"passenger@example.com","passenger"),(2,"admin@example.com","admin"),(3,"ctrl@example.com","controller")])
        c.executemany("INSERT INTO stations(city,name) VALUES(?,?)",
            [("Минск","Центральный автовокзал"),("Брест","Автовокзал Брест"),("Гродно","Автовокзал Гродно")])
        trips = [("Минск","Брест",base+timedelta(days=3),"Автолайн",25.0),
                 ("Минск","Гродно",base+timedelta(hours=10),"Минсктранс",18.5),
                 ("Минск","Брест",base+timedelta(days=1),"Автолайн",27.0)]
        for i,(f,t,d,car,p) in enumerate(trips,1):
            c.execute("INSERT INTO trips(id,from_city,to_city,depart_at,carrier,price) VALUES(?,?,?,?,?,?)",
                      (i,f,t,d.isoformat(),car,p))
            c.executemany("INSERT INTO seats(trip_id,number) VALUES(?,?)",[(i,str(n)) for n in range(1,11)])
    c.commit(); c.close()

def audit(actor, action, args, result):
    c = conn()
    c.execute("INSERT INTO audit_log(ts,actor,action,args,result) VALUES(?,?,?,?,?)",
              (datetime.now().isoformat(), actor, action, json.dumps(args, ensure_ascii=False), str(result)[:300]))
    c.commit(); c.close()

def search_trips(from_city, to_city, date, max_price=None, carrier=None):
    q = "SELECT * FROM trips WHERE from_city=? AND to_city=? AND substr(depart_at,1,10)=? AND status='scheduled'"
    a = [from_city, to_city, date]
    if max_price is not None: q += " AND price<=?"; a.append(max_price)
    if carrier: q += " AND carrier=?"; a.append(carrier)
    c = conn(); rows = [dict(r) for r in c.execute(q+" ORDER BY depart_at", a)]; c.close()
    return rows

def get_seats(trip_id):
    c = conn(); rows = [dict(r) for r in c.execute("SELECT id,number,status FROM seats WHERE trip_id=?", (trip_id,))]; c.close()
    if not rows: raise ServiceError("Рейс не найден")
    return rows

def create_order(user_id, trip_id, seat_id):
    c = conn()
    try:
        if not c.execute("SELECT 1 FROM users WHERE id=?", (user_id,)).fetchone():
            raise ServiceError("401: пользователь не найден")
        trip = c.execute("SELECT * FROM trips WHERE id=?", (trip_id,)).fetchone()
        if not trip: raise ServiceError("404: рейс не найден")
        if datetime.fromisoformat(trip["depart_at"]) < datetime.now(): raise ServiceError("400: рейс уже отправился")
        seat = c.execute("SELECT * FROM seats WHERE id=? AND trip_id=?", (seat_id, trip_id)).fetchone()
        if not seat: raise ServiceError("404: место не найдено")
        if seat["status"] != "free": raise ServiceError("409: место уже занято")
        c.execute("UPDATE seats SET status='reserved' WHERE id=?", (seat_id,))
        cur = c.execute("INSERT INTO orders(user_id,trip_id,seat_id,total,created_at) VALUES(?,?,?,?,?)",
                        (user_id, trip_id, seat_id, trip["price"], datetime.now().isoformat()))
        c.commit(); return {"order_id": cur.lastrowid, "status": "created", "total": trip["price"]}
    finally: c.close()

def pay_order(order_id):
    c = conn()
    try:
        o = c.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
        if not o: raise ServiceError("404: заказ не найден")
        if o["status"] != "created": raise ServiceError("409: заказ уже обработан")
        qr = "QR-" + uuid.uuid4().hex[:12].upper()
        c.execute("UPDATE orders SET status='paid' WHERE id=?", (order_id,))
        c.execute("UPDATE seats SET status='sold' WHERE id=?", (o["seat_id"],))
        cur = c.execute("INSERT INTO tickets(order_id,user_id,trip_id,seat_id,qr) VALUES(?,?,?,?,?)",
                        (order_id, o["user_id"], o["trip_id"], o["seat_id"], qr))
        c.commit(); return {"ticket_id": cur.lastrowid, "qr": qr, "status": "valid"}
    finally: c.close()

def refund_quote(ticket_id):
    c = conn()
    try:
        t = c.execute("SELECT t.*, tr.depart_at, o.total FROM tickets t JOIN trips tr ON tr.id=t.trip_id "
                      "JOIN orders o ON o.id=t.order_id WHERE t.id=?", (ticket_id,)).fetchone()
        if not t: raise ServiceError("404: билет не найден")
        if t["status"] != "valid": raise ServiceError("409: билет уже использован или возвращён")
        hours = (datetime.fromisoformat(t["depart_at"]) - datetime.now()).total_seconds() / 3600
        if hours < 0: raise ServiceError("409: рейс уже отправился, возврат невозможен")
        pct = 100 if hours >= 24 else 50 if hours >= 3 else 0
        return {"ticket_id": ticket_id, "hours_before_departure": round(hours, 1),
                "refund_percent": pct, "refund_amount": round(t["total"] * pct / 100, 2)}
    finally: c.close()

def request_refund(ticket_id):
    q = refund_quote(ticket_id)
    c = conn()
    c.execute("UPDATE tickets SET status='refunded' WHERE id=?", (ticket_id,))
    c.execute("UPDATE seats SET status='free' WHERE id=(SELECT seat_id FROM tickets WHERE id=?)", (ticket_id,))
    c.execute("INSERT INTO refunds(ticket_id,amount,created_at) VALUES(?,?,?)",
              (ticket_id, q["refund_amount"], datetime.now().isoformat()))
    c.commit(); c.close(); return {**q, "status": "refunded"}

def validate_ticket(qr, controller_id):
    c = conn()
    try:
        u = c.execute("SELECT role FROM users WHERE id=?", (controller_id,)).fetchone()
        if not u or u["role"] != "controller": raise ServiceError("403: нужна роль controller")
        t = c.execute("SELECT * FROM tickets WHERE qr=?", (qr,)).fetchone()
        if not t: raise ServiceError("404: билет не найден")
        if t["status"] != "valid": raise ServiceError("409: билет недействителен (" + t["status"] + ")")
        c.execute("UPDATE tickets SET status='used' WHERE id=?", (t["id"],)); c.commit()
        return {"ticket_id": t["id"], "status": "used"}
    finally: c.close()

def recent_orders(user_id, limit=5):
    c = conn()
    rows = [dict(r) for r in c.execute(
        "SELECT o.id order_id,o.status,o.total,tr.from_city,tr.to_city,tr.depart_at FROM orders o "
        "JOIN trips tr ON tr.id=o.trip_id WHERE o.user_id=? ORDER BY o.id DESC LIMIT ?", (user_id, limit))]
    c.close(); return rows

def user_tickets(user_id):
    c = conn()
    rows = [dict(r) for r in c.execute("SELECT id,trip_id,seat_id,qr,status FROM tickets WHERE user_id=?", (user_id,))]
    c.close(); return rows
