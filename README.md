# 📚 Folio — Book Reviews & Recommendations

A full-stack web application for book discovery, AI-powered recommendations, and community reviews. Built with **Flask**, **Flask-SQLAlchemy**, **Flask-RESTful**, and **scikit-learn** — powered by SQLite.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000000?style=flat&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=flat&logo=sqlite&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.3-F7931E?style=flat&logo=scikit-learn&logoColor=white)

---

## ✨ Features

- 🤖 **AI Recommendations** — Collaborative filtering (KNN) suggests similar books based on reader behaviour
- 🔍 **Live Search** — Instant dropdown results as you type, with cover thumbnails and star ratings
- ⭐ **Star Ratings & Reviews** — Interactive 5-star picker, user comments, live-updating averages
- 📈 **Trending Books** — Home page shows the most-rated books from the dataset
- 🗃️ **SQLite + SQLAlchemy ORM** — Persistent, transactional review storage with full CRUD
- 🔗 **RESTful API** — Flask-RESTful resource classes with proper HTTP methods and `marshal` serialization
- 🎨 **Literary UI** — Dark, warm-toned design with animated card grids

---

## 🖥️ Demo

| Home Page | Book Detail | Reviews |
|-----------|-------------|---------|
| 20 trending books | Cover + AI picks | Star picker + comments |

---

## 🗂️ Project Structure

```
project/
│
├── app.py                   # Flask app factory, page routes, RESTful API resources
├── models.py                # SQLAlchemy ORM models (Review)
├── requirements.txt         # Python dependencies
├── folio.db                 # Auto-created SQLite database
│
├── model/
│   ├── train_model.py       # Loads CSVs, trains KNN, saves model.pkl
│   ├── predict.py           # get_recommendations(), search_books(), etc.
│   ├── model.pkl            # Generated after training (~50 MB)
│   ├── Books.csv            # ← you download this
│   ├── Ratings.csv          # ← you download this
│   └── Users.csv            # ← you download this
│
├── templates/
│   └── index.html           # Single Jinja2 template for all pages
│
└── static/
    ├── css/style.css        # All styles; CSS custom property theme
    ├── js/script.js         # Live search, star picker, review AJAX
    └── images/              # Place any local images here
```

---

## 📦 Dataset

This project uses the **Books Recommendation Dataset** by Möbius on Kaggle.

🔗 **[Download here](https://www.kaggle.com/datasets/arashnic/book-recommendation-dataset)**

| File | Rows | Key Columns |
|------|------|-------------|
| `Books.csv` | 271,360 | ISBN, title, author, year, image URLs |
| `Ratings.csv` | 1,149,780 | User-ID, ISBN, Book-Rating (0–10) |
| `Users.csv` | 278,858 | User-ID, Location, Age |

Download and place all three CSV files inside the `model/` folder before training.

---

## 🚀 Quick Start

### 1. Clone the repo

```bash
git clone https://github.com/your-username/folio-book-recommender.git
cd folio-book-recommender
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Download the dataset

Get the three CSV files from Kaggle (link above) and copy them to `model/`.

### 4. Train the model

```bash
python model/train_model.py
```

This takes about 60–90 seconds and creates `model/model.pkl`. You should see:

```
✅  Model saved → model/model.pkl
    Books in pivot : 3,327
```

### 5. Run the app

```bash
python app.py
```

Open [http://localhost:5000](http://localhost:5000) in your browser.

> **Note:** The SQLite database `folio.db` is auto-created on first launch via `db.create_all()`. No manual database setup required.

---

## 🤖 How the ML Works

The recommendation engine uses **Collaborative Filtering** — the same technique used by Netflix and Spotify. It finds books liked by *similar users*, not by analysing book content.

### Training Pipeline

1. Load `Books.csv` and `Ratings.csv` into pandas DataFrames
2. Filter to active users (≥ 50 ratings) and popular books (≥ 20 ratings)
3. Build a **Book × User pivot table** — rows = books, columns = users, values = ratings
4. Convert to a `scipy.sparse.csr_matrix` (the full dense matrix would be ~75 GB)
5. Fit `sklearn.NearestNeighbors(metric='cosine', n_neighbors=11)`
6. Save model + metadata to `model.pkl` via pickle

### At Recommendation Time

1. Look up the selected book's row in the pivot table
2. Call `model.kneighbors()` → returns 8 most similar books + cosine distances
3. Convert distance to a match score: `score = 1 − cosine_distance`
4. Return books with title, author, year, cover image, and score

---

## 🌐 API Routes

### Page Routes

| Method | Route | Description |
|--------|-------|-------------|
| `GET` | `/` | Home — 20 trending books |
| `GET` | `/search?q=<query>` | Full-page search results |
| `GET` | `/book/<isbn>` | Book detail + recommendations + reviews |

### RESTful Review API

| Method | Route | Description |
|--------|-------|-------------|
| `POST` | `/api/reviews` | Create a review `{isbn, name, stars, comment}` |
| `GET` | `/api/reviews/<isbn>` | List all reviews for a book |
| `GET` | `/api/reviews/<isbn>/<id>` | Get a single review by ID |
| `PUT` | `/api/reviews/<isbn>/<id>` | Update a review |
| `DELETE` | `/api/reviews/<isbn>/<id>` | Delete a review |
| `GET` | `/api/reviews/<isbn>/stats` | Get rating stats (avg + count) |

### ML API

| Method | Route | Description |
|--------|-------|-------------|
| `GET` | `/api/search?q=<query>` | Live search results (JSON) |
| `GET` | `/api/recommend/<isbn>` | Recommendations for a book (JSON) |
| `GET` | `/api/popular` | Top 20 popular books (JSON) |

---

## 🗃️ Database — SQLAlchemy ORM

Reviews are stored in a **SQLite database** (`folio.db`) using **Flask-SQLAlchemy** ORM.

### Review Model (`models.py`)

```python
class Review(db.Model):
    __tablename__ = "reviews"

    id         = db.Column(db.Integer, primary_key=True, autoincrement=True)
    isbn       = db.Column(db.String(20),  nullable=False, index=True)
    name       = db.Column(db.String(60),  nullable=False, default="Anonymous")
    stars      = db.Column(db.Integer,     nullable=False)
    comment    = db.Column(db.String(800), nullable=True)
    date       = db.Column(db.String(20),  nullable=False)
    created_at = db.Column(db.DateTime,    nullable=False, default=datetime.utcnow)
```

### Why SQLite + SQLAlchemy?

| Feature | Benefit |
|---------|---------|
| **ACID transactions** | No data corruption from concurrent writes |
| **Indexed queries** | `isbn` column is indexed for fast lookups |
| **ORM** | Pythonic model classes instead of raw SQL |
| **Serialization** | `to_dict()` and `marshal()` for clean JSON responses |
| **Full CRUD** | Create, Read, Update, Delete — not just Create + Read |
| **Zero setup** | SQLite is built into Python — no server to install |

---

## ⭐ Review System

### Submission Flow

1. User fills in name, selects stars, writes comment → clicks *Post Review*
2. JavaScript sends `POST /api/reviews` with JSON body (no page reload)
3. Flask-RESTful `ReviewListResource` validates input via `reqparse`
4. SQLAlchemy creates a `Review` ORM object and commits to `folio.db`
5. Response includes the new review + updated stats (avg + count)
6. New review card appears at the top of the list instantly
7. Average rating and star display update in real time

### Example API Usage

**Create a review:**
```bash
curl -X POST http://localhost:5000/api/reviews \
  -H "Content-Type: application/json" \
  -d '{"isbn": "0316769487", "name": "Jane", "stars": 5, "comment": "Loved it!"}'
```

**Get all reviews for a book:**
```bash
curl http://localhost:5000/api/reviews/0316769487
```

**Update a review:**
```bash
curl -X PUT http://localhost:5000/api/reviews/0316769487/1 \
  -H "Content-Type: application/json" \
  -d '{"stars": 4, "comment": "Updated my review"}'
```

**Delete a review:**
```bash
curl -X DELETE http://localhost:5000/api/reviews/0316769487/1
```

---

## 🔍 Search Bar

The search bar has two modes:

- **Live dropdown** — fires 280 ms after you stop typing, shows top 8 results with cover thumbnail, author, year, and star rating. Click any result to jump to that book.
- **Full-page search** — press Enter or click Search for up to 24 results in a card grid.

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| Web framework | Flask 3.0 |
| ORM | Flask-SQLAlchemy 3.1 |
| Database | SQLite 3 (via Python built-in `sqlite3`) |
| API layer | Flask-RESTful 0.3 (Resource classes, reqparse, marshal) |
| Templating | Jinja2 (bundled with Flask) |
| ML algorithm | scikit-learn — NearestNeighbors (cosine KNN) |
| Data wrangling | pandas, numpy |
| Sparse matrix | scipy.sparse.csr_matrix |
| Model storage | pickle |
| Frontend | HTML5, CSS3, Vanilla JS (ES2020) |
| Fonts | Playfair Display + DM Sans (Google Fonts) |

---

## 📋 Requirements

```
flask==3.0.0
flask-sqlalchemy==3.1.1
flask-restful==0.3.10
pandas==2.1.4
numpy==1.26.2
scikit-learn==1.3.2
scipy==1.11.4
```

---

## 📁 Add to .gitignore

Create a `.gitignore` to avoid committing large files:

```
model/model.pkl
model/Books.csv
model/Ratings.csv
model/Users.csv
*.db
reviews.json
__pycache__/
*.pyc
.env
```

---

## 🔮 Ideas for Extending

- Add **user authentication** with Flask-Login so reviews are tied to accounts
- Add **genre filters** by enriching data with the Google Books API
- Switch to **Matrix Factorisation (SVD)** for better cold-start recommendations
- Add **pagination** to the review API with `page` and `per_page` query params
- Migrate to **PostgreSQL** for production deployment
- Add **Swagger/OpenAPI** docs with `flask-restx` or `flasgger`
- Deploy to **Render / Railway / Fly.io** — the app is stateless except for `model.pkl` and `folio.db`

---

## 📄 License

MIT — free to use, modify, and distribute.
