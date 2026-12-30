import os, sqlite3, secrets
from datetime import datetime, date
from functools import wraps
from flask import Flask, g, request, jsonify, session, render_template
from werkzeug.security import generate_password_hash, check_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get('DATABASE_PATH', os.path.join(BASE, 'agri_ascension.db'))
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'change-this-secret-before-deployment-' + secrets.token_hex(8))
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax')

PRODUCTS = [
 ('p1','Manual Knapsack Sprayer','Sprayers','FarmPro',1899,'16L tank · manual pressure','https://images.unsplash.com/photo-1592982537447-6f2a6a0a5f5b?w=700'),
 ('p2','Battery Power Sprayer','Sprayers','KisanKraft',5499,'12V battery · 16L tank','https://images.unsplash.com/photo-1592982537447-6f2a6a0a5f5b?w=700'),
 ('p3','Portable Water Pump','Pumps','Honda',8999,'2 inch outlet · petrol','https://images.unsplash.com/photo-1581092160607-ee22621dd758?w=700'),
 ('p4','Brush Cutter','Weeders','KisanKraft',12499,'2-stroke engine · multi-tool','https://images.unsplash.com/photo-1500382017468-9049fed747ef?w=700'),
 ('p5','Mini Power Weeder','Weeders','VST',38999,'Compact tiller · small farms','https://images.unsplash.com/photo-1500382017468-9049fed747ef?w=700'),
 ('p6','Seed Drill (Manual)','Seeders','FarmPro',2499,'Multi-row · adjustable spacing','https://images.unsplash.com/photo-1523742811664-5f2a6a0a5f5b?w=700'),
 ('p7','Electric Chaff Cutter','Chaff Cutters','FarmPro',15999,'Electric motor · safety guard','https://images.unsplash.com/photo-1500382017468-9049fed747ef?w=700'),
 ('p8','Mini Tractor','Tractors','Mahindra',199000,'Compact utility tractor · demo listing','https://images.unsplash.com/photo-1530267981375-f0de937f5f13?w=700'),
 ('p9','Power Tiller','Tillers','TAFE',78500,'Compact tiller · demo listing','https://images.unsplash.com/photo-1500382017468-9049fed747ef?w=700'),
 ('p10','Drip Irrigation Kit','Irrigation','FarmPro',3299,'Starter kit · small plot','https://images.unsplash.com/photo-1523742811664-5f2a6a0a5f5b?w=700'),
 ('p11','Sprinkler Set','Irrigation','Jain',1799,'Rotating sprinkler · set of 4','https://images.unsplash.com/photo-1523742811664-5f2a6a0a5f5b?w=700'),
 ('p12','Power Reaper','Harvesters','VST',119000,'Walk-behind · demo listing','https://images.unsplash.com/photo-1530267981375-f0de937f5f13?w=700')
]

def db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys=ON')
    return g.db

@app.teardown_appcontext
def close_db(_):
    conn = g.pop('db', None)
    if conn: conn.close()

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript('''
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, village TEXT DEFAULT '', created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS products(id TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, brand TEXT NOT NULL, price INTEGER NOT NULL, specs TEXT NOT NULL, image TEXT NOT NULL, available INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS goals(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), product_id TEXT REFERENCES products(id), title TEXT NOT NULL, target INTEGER NOT NULL, saved INTEGER DEFAULT 0, created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS deposits(id INTEGER PRIMARY KEY, goal_id INTEGER NOT NULL REFERENCES goals(id), amount INTEGER NOT NULL, created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS rentals(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), equipment TEXT NOT NULL, booking_date TEXT NOT NULL, slot TEXT NOT NULL, token INTEGER DEFAULT 100, status TEXT DEFAULT 'Pending', created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS listings(id INTEGER PRIMARY KEY, seller_id INTEGER NOT NULL REFERENCES users(id), title TEXT NOT NULL, category TEXT NOT NULL, price INTEGER NOT NULL, description TEXT DEFAULT '', created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS schemes(id INTEGER PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL, link TEXT DEFAULT '');
    ''')
    for p in PRODUCTS:
        conn.execute('INSERT OR IGNORE INTO products(id,name,category,brand,price,specs,image) VALUES(?,?,?,?,?,?,?)', p)
    for s in [('PM-KISAN','Eligible farmer families may receive income support under the scheme.','https://pmkisan.gov.in/'),('PM Fasal Bima Yojana','Crop insurance support against notified risks.','https://pmfby.gov.in/'),('Kisan Credit Card','Credit access for eligible agriculture and allied activities.','https://www.myscheme.gov.in/')]:
        conn.execute('INSERT OR IGNORE INTO schemes(name,description,link) VALUES(?,?,?)',s)
    conn.commit(); conn.close()

init_db()

def login_required(fn):
    @wraps(fn)
    def inner(*a, **kw):
        if not session.get('user_id'): return jsonify(error='Please login first'), 401
        return fn(*a, **kw)
    return inner

def user_row(): return db().execute('SELECT id,name,phone,village FROM users WHERE id=?',(session['user_id'],)).fetchone()

@app.get('/')
def home(): return render_template('index.html')

@app.post('/api/register')
def register():
    d=request.get_json(force=True); name=(d.get('name') or '').strip(); phone=(d.get('phone') or '').strip(); password=d.get('password') or ''; village=(d.get('village') or '').strip()
    if not name or len(phone)<8 or len(password)<6: return jsonify(error='Enter name, valid phone number and password (minimum 6 characters).'),400
    try:
        cur=db().execute('INSERT INTO users(name,phone,password_hash,village,created_at) VALUES(?,?,?,?,?)',(name,phone,generate_password_hash(password),village,datetime.utcnow().isoformat()))
        db().commit(); session['user_id']=cur.lastrowid
        return jsonify(user=dict(user_row()))
    except sqlite3.IntegrityError: return jsonify(error='This phone number is already registered.'),409

@app.post('/api/login')
def login():
    d=request.get_json(force=True); row=db().execute('SELECT * FROM users WHERE phone=?',(d.get('phone','').strip(),)).fetchone()
    if not row or not check_password_hash(row['password_hash'],d.get('password','')): return jsonify(error='Incorrect phone number or password.'),401
    session['user_id']=row['id']; return jsonify(user=dict(user_row()))

@app.post('/api/logout')
def logout(): session.clear(); return jsonify(ok=True)

@app.get('/api/me')
def me():
    if not session.get('user_id'): return jsonify(user=None)
    return jsonify(user=dict(user_row()))

@app.get('/api/products')
def products():
    q=request.args.get('q','').lower(); cat=request.args.get('category',''); brand=request.args.get('brand',''); maxp=request.args.get('max_price',type=int)
    sql='SELECT * FROM products WHERE available=1'; args=[]
    if q: sql+=' AND (lower(name) LIKE ? OR lower(specs) LIKE ?)'; args += [f'%{q}%',f'%{q}%']
    if cat: sql+=' AND category=?'; args.append(cat)
    if brand: sql+=' AND brand=?'; args.append(brand)
    if maxp: sql+=' AND price<=?'; args.append(maxp)
    return jsonify(products=[dict(x) for x in db().execute(sql+' ORDER BY price',args)])

@app.get('/api/products/<pid>')
def product(pid):
    x=db().execute('SELECT * FROM products WHERE id=?',(pid,)).fetchone()
    return (jsonify(product=dict(x)),200) if x else (jsonify(error='Product not found'),404)

@app.get('/api/goals')
@login_required
def goals():
    rows=db().execute('SELECT g.*,p.name product_name FROM goals g LEFT JOIN products p ON p.id=g.product_id WHERE g.user_id=? ORDER BY g.id DESC',(session['user_id'],)).fetchall()
    return jsonify(goals=[dict(x) for x in rows])

@app.post('/api/goals')
@login_required
def create_goal():
    d=request.get_json(force=True); title=(d.get('title') or '').strip(); target=d.get('target',0); pid=d.get('product_id')
    if not title or not isinstance(target,int) or target<100: return jsonify(error='Goal name and target of at least ₹100 are required.'),400
    cur=db().execute('INSERT INTO goals(user_id,product_id,title,target,created_at) VALUES(?,?,?,?,?)',(session['user_id'],pid,title,target,datetime.utcnow().isoformat())); db().commit()
    return jsonify(goal_id=cur.lastrowid),201

@app.post('/api/goals/<int:gid>/deposit')
@login_required
def deposit(gid):
    d=request.get_json(force=True); amount=d.get('amount')
    if not isinstance(amount,int) or amount<1 or amount>100000: return jsonify(error='Enter an amount between ₹1 and ₹1,00,000.'),400
    row=db().execute('SELECT * FROM goals WHERE id=? AND user_id=?',(gid,session['user_id'])).fetchone()
    if not row: return jsonify(error='Goal not found'),404
    db().execute('INSERT INTO deposits(goal_id,amount,created_at) VALUES(?,?,?)',(gid,amount,datetime.utcnow().isoformat()))
    db().execute('UPDATE goals SET saved=saved+? WHERE id=?',(amount,gid)); db().commit()
    updated=db().execute('SELECT * FROM goals WHERE id=?',(gid,)).fetchone(); return jsonify(goal=dict(updated),demo=True)

@app.get('/api/rentals')
@login_required
def rentals():
    rows=db().execute('SELECT * FROM rentals WHERE user_id=? ORDER BY id DESC',(session['user_id'],)).fetchall(); return jsonify(rentals=[dict(x) for x in rows])

@app.post('/api/rentals')
@login_required
def create_rental():
    d=request.get_json(force=True); equipment=(d.get('equipment') or '').strip(); day=d.get('date',''); slot=d.get('slot','')
    try: date.fromisoformat(day)
    except: return jsonify(error='Choose a valid booking date.'),400
    if not equipment or not slot: return jsonify(error='Choose equipment and a time slot.'),400
    cur=db().execute('INSERT INTO rentals(user_id,equipment,booking_date,slot,token,status,created_at) VALUES(?,?,?,?,100,?,?)',(session['user_id'],equipment,day,slot,'Demo request · payment not collected',datetime.utcnow().isoformat())); db().commit()
    return jsonify(booking_id=cur.lastrowid,token=100,status='Demo request · payment not collected'),201

@app.get('/api/schemes')
def schemes(): return jsonify(schemes=[dict(x) for x in db().execute('SELECT * FROM schemes')])

@app.get('/api/market')
def market(): return jsonify(listings=[dict(x) for x in db().execute('SELECT l.*,u.name seller FROM listings l JOIN users u ON u.id=l.seller_id ORDER BY l.id DESC')])

@app.post('/api/market')
@login_required
def add_listing():
    d=request.get_json(force=True); title=(d.get('title') or '').strip(); category=(d.get('category') or 'Other').strip(); price=d.get('price'); desc=(d.get('description') or '').strip()
    if not title or not isinstance(price,int) or price<1: return jsonify(error='Enter item name and valid price.'),400
    db().execute('INSERT INTO listings(seller_id,title,category,price,description,created_at) VALUES(?,?,?,?,?,?)',(session['user_id'],title,category,price,desc,datetime.utcnow().isoformat())); db().commit(); return jsonify(ok=True),201

@app.get('/api/health')
def health(): return jsonify(status='ok',app='Agri Ascension',database='connected')

if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.environ.get('PORT',5000)),debug=os.environ.get('FLASK_DEBUG')=='1')
