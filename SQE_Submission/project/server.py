"""Food Ordering Web - static site + small JSON API (Python standard library only).
Run:  python server.py     then open http://localhost:8000
"""
import json, re, uuid
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

PORT = 8000
USERS = {"test@example.com": "Test@1234"}          # dummy account
ORDERS, MESSAGES = [], []
EMAIL = r"[^@\s]+@[^@\s]+\.[^@\s]+"

def load_foods():
    foods, seen = [], set()
    for page in ("foods.html", "index.html"):
        try:
            html = open(page, encoding="utf-8").read()
        except OSError:
            continue
        for name, price in re.findall(r"<h4>(.*?)</h4>\s*<p class=\"food-price\">\$\s*([\d.]+)</p>", html):
            if name not in seen:
                seen.add(name)
                foods.append({"id": len(foods) + 1, "name": name.strip(), "price": float(price)})
    return foods
FOODS = load_foods()

class H(SimpleHTTPRequestHandler):
    def send_json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(n) or b"{}")
            return data if isinstance(data, dict) else None
        except ValueError:
            return None

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/api/foods":
            q = parse_qs(u.query).get("q", [""])[0].strip().lower()
            r = [f for f in FOODS if q in f["name"].lower()]
            return self.send_json(200, {"count": len(r), "foods": r})
        if u.path.startswith("/api/foods/"):
            try:
                fid = int(u.path.rsplit("/", 1)[1])
            except ValueError:
                return self.send_json(400, {"error": "Food id must be a number"})
            f = next((f for f in FOODS if f["id"] == fid), None)
            return self.send_json(200, f) if f else self.send_json(404, {"error": "Food not found"})
        if u.path.startswith("/api/orders/"):
            o = next((o for o in ORDERS if o["orderId"] == u.path.rsplit("/", 1)[1]), None)
            return self.send_json(200, o) if o else self.send_json(404, {"error": "Order not found"})
        if u.path.startswith("/api/"):
            return self.send_json(404, {"error": "Unknown endpoint"})
        super().do_GET()

    def do_POST(self):
        p = urlparse(self.path).path
        d = self.read_json()
        if d is None:
            return self.send_json(400, {"error": "Invalid JSON body"})
        if p == "/api/login":
            email, pw = str(d.get("email", "")).strip(), str(d.get("password", ""))
            if not email or not pw:
                return self.send_json(400, {"error": "Email and password are required"})
            if USERS.get(email) != pw:
                return self.send_json(401, {"error": "Invalid email or password"})
            return self.send_json(200, {"message": "Login successful", "token": uuid.uuid4().hex})
        if p == "/api/orders":
            err, total, items = {}, 0.0, d.get("items")
            if not re.fullmatch(r"[A-Za-z ]{2,50}", str(d.get("name", "")).strip()): err["name"] = "Name: 2-50 letters only"
            if not re.fullmatch(r"\d{10,15}", str(d.get("phone", "")).strip()): err["phone"] = "Phone: 10-15 digits only"
            if not re.fullmatch(EMAIL, str(d.get("email", "")).strip()): err["email"] = "Invalid email"
            if len(str(d.get("address", "")).strip()) < 5: err["address"] = "Address: at least 5 characters"
            if not isinstance(items, list) or not items:
                err["items"] = "At least one item is required"
            else:
                for it in items:
                    it = it if isinstance(it, dict) else {}
                    f = next((f for f in FOODS if f["id"] == it.get("foodId")), None)
                    q = it.get("qty")
                    if not f:
                        err["items"] = "Unknown food id"; break
                    if not isinstance(q, int) or isinstance(q, bool) or not 1 <= q <= 20:
                        err["items"] = "Qty must be 1-20"; break
                    total += f["price"] * q
            if err:
                return self.send_json(400, {"error": "Validation failed", "fields": err})
            o = {"orderId": uuid.uuid4().hex[:8], "total": round(total, 2), "status": "Confirmed"}
            ORDERS.append(o)
            return self.send_json(201, o)
        if p == "/api/contact":
            err = {}
            if len(str(d.get("name", "")).strip()) < 2: err["name"] = "Name required"
            if not re.fullmatch(EMAIL, str(d.get("email", "")).strip()): err["email"] = "Invalid email"
            if not 5 <= len(str(d.get("message", "")).strip()) <= 500: err["message"] = "Message: 5-500 characters"
            if err:
                return self.send_json(400, {"error": "Validation failed", "fields": err})
            MESSAGES.append(d)
            return self.send_json(201, {"message": "Message received"})
        self.send_json(404, {"error": "Unknown endpoint"})

if __name__ == "__main__":
    print(f"Food Ordering Web running at http://localhost:{PORT}  (Ctrl+C to stop)")
    ThreadingHTTPServer(("", PORT), H).serve_forever()
