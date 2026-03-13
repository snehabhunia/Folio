# 📚 Folio — Book Reviews & Recommendations

A full-stack web application for book discovery, AI-powered recommendations, and community reviews. Built with **Flask**, **scikit-learn**, and **vanilla JavaScript** — no database required.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000000?style=flat&logo=flask&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.3-F7931E?style=flat&logo=scikit-learn&logoColor=white)

---

## ✨ Features

- 🤖 **AI Recommendations** — Collaborative filtering (KNN) suggests similar books based on reader behaviour
- 🔍 **Live Search** — Instant dropdown results as you type, with cover thumbnails and star ratings
- ⭐ **Star Ratings & Reviews** — Interactive 5-star picker, user comments, live-updating averages
- 📈 **Trending Books** — Home page shows the most-rated books from the dataset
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
├── app.py                   # Flask routes, review API, entry-point
├── requirements.txt         # Python dependencies
├── reviews.json             # Auto-created; stores all user reviews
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

| Method | Route | Description |
|--------|-------|-------------|
| `GET` | `/` | Home — 20 trending books |
| `GET` | `/search?q=<query>` | Full-page search results |
| `GET` | `/book/<isbn>` | Book detail + recommendations + reviews |
| `POST` | `/api/review` | Submit a review `{isbn, name, stars, comment}` |
| `GET` | `/api/reviews/<isbn>` | Get all reviews for a book (JSON) |
| `GET` | `/api/search?q=<query>` | Live search results (JSON) |
| `GET` | `/api/recommend/<isbn>` | Recommendations for a book (JSON) |
| `GET` | `/api/popular` | Top 20 popular books (JSON) |

---

## ⭐ Review System

Reviews are stored in `reviews.json` at the project root — no database needed.

**Submission flow:**
1. User fills in name, selects stars, writes comment → clicks *Post Review*
2. JavaScript sends `POST /api/review` with JSON body (no page reload)
3. Flask validates and appends the review to `reviews.json`
4. New review card appears at the top of the list instantly
5. Average rating and star display update in real time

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
| Templating | Jinja2 (bundled with Flask) |
| ML algorithm | scikit-learn — NearestNeighbors (cosine KNN) |
| Data wrangling | pandas, numpy |
| Sparse matrix | scipy.sparse.csr_matrix |
| Model storage | pickle |
| Review storage | JSON file (no database) |
| Frontend | HTML5, CSS3, Vanilla JS (ES2020) |
| Fonts | Playfair Display + DM Sans (Google Fonts) |

---

## 📋 Requirements

```
flask==3.0.0
pandas==2.1.4
numpy==1.26.2
scikit-learn==1.3.2
scipy==1.11.4
pickle5==0.0.11
```

---

## 📁 Add to .gitignore

Create a `.gitignore` to avoid committing large files:

```
model/model.pkl
model/Books.csv
model/Ratings.csv
model/Users.csv
reviews.json
__pycache__/
*.pyc
.env
```

---

## 🔮 Ideas for Extending

- Replace `reviews.json` with **SQLite** via Flask-SQLAlchemy for better scalability
- Add **user authentication** with Flask-Login so reviews are tied to accounts
- Add **genre filters** by enriching data with the Google Books API
- Switch to **Matrix Factorisation (SVD)** for better cold-start recommendations
- Deploy to **Render / Railway / Fly.io** — the app is stateless except for `model.pkl` and `reviews.json`

---

## 📄 License

MIT — free to use, modify, and distribute.
