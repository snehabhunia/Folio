"""
app.py  — Flask application entry-point
Includes: book recommendations, search, reviews (SQLAlchemy + Flask-RESTful)
"""

from flask import Flask, render_template, request, redirect, url_for
from flask_restful import Api, Resource, reqparse, marshal, fields
import sys, os, time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "model"))
import predict

from models import db, Review

# ── App factory ──────────────────────────────────────────────────────────────

def create_app():
    app = Flask(__name__)

    # ── SQLAlchemy configuration ─────────────────────────────────────────────
    basedir = os.path.abspath(os.path.dirname(__file__))
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{os.path.join(basedir, 'folio.db')}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SECRET_KEY"] = "folio-secret-key"

    # ── Initialize extensions ────────────────────────────────────────────────
    db.init_app(app)
    api = Api(app)

    # ── Create tables on first run ───────────────────────────────────────────
    with app.app_context():
        db.create_all()

    # ── Helper: query review stats from DB ───────────────────────────────────
    def get_book_stats(isbn):
        """Get average rating and count for a book via SQLAlchemy."""
        reviews = Review.query.filter_by(isbn=isbn).all()
        if not reviews:
            return {"avg": 0, "count": 0}
        avg = sum(r.stars for r in reviews) / len(reviews)
        return {"avg": round(avg, 1), "count": len(reviews)}

    def get_book_reviews(isbn):
        """Get all reviews for a book, newest first."""
        reviews = Review.query.filter_by(isbn=isbn)\
                       .order_by(Review.created_at.desc()).all()
        return [r.to_dict() for r in reviews]

    # ── Page Routes ──────────────────────────────────────────────────────────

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
        query = request.args.get("q", "").strip()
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
        recs    = predict.get_recommendations(isbn, n=8)
        reviews = get_book_reviews(isbn)
        stats   = get_book_stats(isbn)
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

    # ══════════════════════════════════════════════════════════════════════════
    # RESTful API Resources (Flask-RESTful)
    # ══════════════════════════════════════════════════════════════════════════

    # ── Marshal fields for consistent JSON output ────────────────────────────
    review_fields = {
        "id":      fields.Integer,
        "isbn":    fields.String,
        "name":    fields.String,
        "stars":   fields.Integer,
        "comment": fields.String,
        "date":    fields.String,
    }

    stats_fields = {
        "avg":   fields.Float,
        "count": fields.Integer,
    }

    # ── POST /api/reviews  — Create a new review ─────────────────────────────
    # ── GET  /api/reviews/<isbn>  — List reviews for a book ──────────────────

    class ReviewListResource(Resource):
        """
        POST /api/reviews       → Create a new review
        GET  /api/reviews/<isbn> → Get all reviews for a book
        """

        def post(self):
            parser = reqparse.RequestParser()
            parser.add_argument("isbn",    type=str, required=True,  help="ISBN is required")
            parser.add_argument("name",    type=str, required=False, default="Anonymous")
            parser.add_argument("stars",   type=int, required=True,  help="Star rating (1-5) is required")
            parser.add_argument("comment", type=str, required=False, default="")
            args = parser.parse_args()

            # Validate
            isbn    = args["isbn"].strip()
            name    = (args["name"] or "Anonymous").strip()[:60]
            stars   = args["stars"]
            comment = (args["comment"] or "").strip()[:800]

            if not isbn or stars < 1 or stars > 5:
                return {"ok": False, "error": "Invalid input: isbn required, stars must be 1-5"}, 400

            # Create review via ORM
            review = Review(
                isbn=isbn,
                name=name,
                stars=stars,
                comment=comment,
                date=time.strftime("%b %d, %Y"),
            )
            db.session.add(review)
            db.session.commit()

            return {
                "ok":     True,
                "review": marshal(review, review_fields),
                "stats":  marshal(get_book_stats(isbn), stats_fields),
            }, 201

    class ReviewDetailResource(Resource):
        """
        GET    /api/reviews/<isbn>          → List all reviews for a book
        GET    /api/reviews/<isbn>/<int:id> → Get a single review
        PUT    /api/reviews/<isbn>/<int:id> → Update a review
        DELETE /api/reviews/<isbn>/<int:id> → Delete a review
        """

        def get(self, isbn, review_id=None):
            if review_id:
                # GET single review
                review = Review.query.filter_by(isbn=isbn, id=review_id).first()
                if not review:
                    return {"error": "Review not found"}, 404
                return marshal(review, review_fields), 200

            # GET all reviews for this ISBN
            reviews = Review.query.filter_by(isbn=isbn)\
                           .order_by(Review.created_at.desc()).all()
            return {
                "reviews": [marshal(r, review_fields) for r in reviews],
                "stats":   marshal(get_book_stats(isbn), stats_fields),
            }, 200

        def put(self, isbn, review_id):
            """Update an existing review."""
            review = Review.query.filter_by(isbn=isbn, id=review_id).first()
            if not review:
                return {"error": "Review not found"}, 404

            parser = reqparse.RequestParser()
            parser.add_argument("name",    type=str, required=False)
            parser.add_argument("stars",   type=int, required=False)
            parser.add_argument("comment", type=str, required=False)
            args = parser.parse_args()

            if args["name"] is not None:
                review.name = args["name"].strip()[:60]
            if args["stars"] is not None:
                if args["stars"] < 1 or args["stars"] > 5:
                    return {"error": "Stars must be 1-5"}, 400
                review.stars = args["stars"]
            if args["comment"] is not None:
                review.comment = args["comment"].strip()[:800]

            db.session.commit()

            return {
                "ok":     True,
                "review": marshal(review, review_fields),
                "stats":  marshal(get_book_stats(isbn), stats_fields),
            }, 200

        def delete(self, isbn, review_id):
            """Delete a review."""
            review = Review.query.filter_by(isbn=isbn, id=review_id).first()
            if not review:
                return {"error": "Review not found"}, 404

            db.session.delete(review)
            db.session.commit()

            return {
                "ok":    True,
                "stats": marshal(get_book_stats(isbn), stats_fields),
            }, 200

    # ── GET /api/reviews/<isbn>/stats  — Get rating stats only ───────────────

    class ReviewStatsResource(Resource):
        """GET /api/reviews/<isbn>/stats → Average rating + count"""

        def get(self, isbn):
            return marshal(get_book_stats(isbn), stats_fields), 200

    # ── ML API Resources ─────────────────────────────────────────────────────

    class SearchResource(Resource):
        """GET /api/search?q=<query> → Live search results"""

        def get(self):
            q = request.args.get("q", "").strip()
            results = predict.search_books(q, limit=12)
            for b in results:
                b["stats"] = get_book_stats(b["isbn"])
            return results, 200

    class RecommendResource(Resource):
        """GET /api/recommend/<isbn> → Book recommendations"""

        def get(self, isbn):
            return predict.get_recommendations(isbn), 200

    class PopularResource(Resource):
        """GET /api/popular → Top 20 popular books"""

        def get(self):
            return predict.get_popular_books(20), 200

    # ── Register RESTful routes ──────────────────────────────────────────────

    # Review CRUD
    api.add_resource(ReviewListResource,
                     "/api/reviews")
    api.add_resource(ReviewDetailResource,
                     "/api/reviews/<string:isbn>",
                     "/api/reviews/<string:isbn>/<int:review_id>")
    api.add_resource(ReviewStatsResource,
                     "/api/reviews/<string:isbn>/stats")

    # ML endpoints
    api.add_resource(SearchResource,    "/api/search")
    api.add_resource(RecommendResource, "/api/recommend/<string:isbn>")
    api.add_resource(PopularResource,   "/api/popular")

    return app


# ── Run ──────────────────────────────────────────────────────────────────────

app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)