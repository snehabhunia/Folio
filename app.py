"""
app.py  — Flask application entry-point
Includes: book recommendations, search, reviews, star ratings
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for
import sys, os, json, time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "model"))
import predict

app = Flask(__name__)

# ── Simple JSON "database" for reviews ──────────────────────────────────────
REVIEWS_FILE = os.path.join(os.path.dirname(__file__), "reviews.json")

def load_reviews():
    if not os.path.exists(REVIEWS_FILE):
        return {}
    with open(REVIEWS_FILE, "r") as f:
        return json.load(f)

def save_reviews(data):
    with open(REVIEWS_FILE, "w") as f:
        json.dump(data, f, indent=2)

def get_book_reviews(isbn):
    return load_reviews().get(isbn, [])

def get_book_stats(isbn):
    reviews = get_book_reviews(isbn)
    if not reviews:
        return {"avg": 0, "count": 0}
    avg = sum(r["stars"] for r in reviews) / len(reviews)
    return {"avg": round(avg, 1), "count": len(reviews)}

# ── Routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    try:
        popular = predict.get_popular_books(20)
    except FileNotFoundError:
        popular = []
    for b in popular:
        b["stats"] = get_book_stats(b["isbn"])
    return render_template("index.html", popular=popular, model_ready=bool(popular))


@app.route("/search")
def search():
    query   = request.args.get("q", "").strip()
    results = []
    if query:
        results = predict.search_books(query, limit=24)
        for b in results:
            b["stats"] = get_book_stats(b["isbn"])
    return render_template("index.html",
                           search_results=results,
                           query=query,
                           model_ready=True)


@app.route("/book/<isbn>")
def book_detail(isbn):
    book = predict.get_book_by_isbn(isbn)
    if book is None:
        return redirect(url_for("index"))
    recs     = predict.get_recommendations(isbn, n=8)
    reviews  = get_book_reviews(isbn)
    stats    = get_book_stats(isbn)
    for b in recs:
        b["stats"] = get_book_stats(b["isbn"])
    return render_template("index.html",
                           selected_book=book,
                           recommendations=recs,
                           reviews=reviews,
                           stats=stats,
                           model_ready=True)

@app.route("/recommend/<isbn>")
def recommend(isbn):
    return redirect(url_for("book_detail", isbn=isbn))


# ── Review API ───────────────────────────────────────────────────────────────

@app.route("/api/review", methods=["POST"])
def add_review():
    data     = request.get_json(silent=True) or {}
    isbn     = data.get("isbn", "").strip()
    name     = data.get("name", "Anonymous").strip() or "Anonymous"
    stars    = int(data.get("stars", 5))
    comment  = data.get("comment", "").strip()

    if not isbn or stars < 1 or stars > 5:
        return jsonify({"ok": False, "error": "Invalid input"}), 400

    all_reviews  = load_reviews()
    book_reviews = all_reviews.get(isbn, [])
    review = {
        "id":      int(time.time() * 1000),
        "name":    name[:60],
        "stars":   stars,
        "comment": comment[:800],
        "date":    time.strftime("%b %d, %Y"),
    }
    book_reviews.insert(0, review)
    all_reviews[isbn] = book_reviews
    save_reviews(all_reviews)

    return jsonify({"ok": True, "review": review, "stats": get_book_stats(isbn)})


@app.route("/api/reviews/<isbn>")
def get_reviews_api(isbn):
    return jsonify(get_book_reviews(isbn))


# ── Existing JSON APIs ────────────────────────────────────────────────────────

@app.route("/api/search")
def api_search():
    q = request.args.get("q", "").strip()
    results = predict.search_books(q, limit=12)
    for b in results:
        b["stats"] = get_book_stats(b["isbn"])
    return jsonify(results)

@app.route("/api/recommend/<isbn>")
def api_recommend(isbn):
    return jsonify(predict.get_recommendations(isbn))

@app.route("/api/popular")
def api_popular():
    return jsonify(predict.get_popular_books(20))


if __name__ == "__main__":
    app.run(debug=True, port=5000)