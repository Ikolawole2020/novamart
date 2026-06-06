# NovaMart — E-Commerce Website

## Website features
- 🛒 Product catalog with search + filters + pagination
- 🔎 Product details
- 🧾 Cart (add / update quantity / remove)
- ✅ Checkout (saves orders to SQLite)
- 🔐 Register / Login / Logout
- 👤 Account page with order history
- 🔔 Notifications + cart drawer

## Setup & run
1) Install dependencies
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

2) Seed products
```bash
python seed.py
```

3) Start the server
```bash
python app.py
```

Open: http://127.0.0.1:5000


