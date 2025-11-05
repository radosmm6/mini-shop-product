from flask import Flask, request, jsonify, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///app.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
migrate = Migrate(app, db)

class Product(db.Model):
    __tablename__ = "products"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    sku = db.Column(db.String(50), unique=True, nullable=False)
    price = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    stock = db.Column(db.Integer, default=0, nullable=False)

@app.get("/ping")
def ping():
    return {"pong": True}

def validate_product(data, partial=False):
    req = ["name","sku","price","category","stock"]
    if not partial:
        for k in req:
            if k not in data: return False, f"Missing field: {k}"
    if "price" in data and float(data["price"]) < 0: return False, "price must be >= 0"
    if "stock" in data and int(data["stock"]) < 0: return False, "stock must be >= 0"
    return True, None

@app.get("/products")
def list_products():
    items = Product.query.all()
    return jsonify([{
        "id": p.id, "name": p.name, "sku": p.sku,
        "price": p.price, "category": p.category, "stock": p.stock
    } for p in items])

@app.get("/products/<int:pid>")
def get_product(pid):
    p = Product.query.get(pid)
    if not p: return {"error": "not found"}, 404
    return {"id": p.id, "name": p.name, "sku": p.sku, "price": p.price, "category": p.category, "stock": p.stock}

@app.post("/products")
def create_product():
    data = request.get_json() or {}
    ok, err = validate_product(data)
    if not ok: return {"error": err}, 400
    if Product.query.filter_by(sku=data.get("sku")).first():
        return {"error": "sku must be unique"}, 400
    p = Product(**data)
    db.session.add(p); db.session.commit()
    return {"id": p.id}, 201

@app.put("/products/<int:pid>")
def update_product(pid):
    p = Product.query.get(pid)
    if not p: return {"error": "not found"}, 404
    data = request.get_json() or {}
    ok, err = validate_product(data, partial=True)
    if not ok: return {"error": err}, 400
    if "sku" in data and Product.query.filter(Product.sku==data["sku"], Product.id!=pid).first():
        return {"error": "sku must be unique"}, 400
    for k, v in data.items(): setattr(p, k, v)
    db.session.commit()
    return {"updated": True}

@app.delete("/products/<int:pid>")
def delete_product(pid):
    p = Product.query.get(pid)
    if not p: return {"error": "not found"}, 404
    db.session.delete(p); db.session.commit()
    return {"deleted": True}

@app.get("/")
def home():
    return render_template("index.html")
