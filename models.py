"""
models.py  — SQLAlchemy ORM models for Folio

Database: SQLite  (folio.db)
ORM:      Flask-SQLAlchemy
"""

from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Review(db.Model):
    """A user-submitted book review with star rating."""

    __tablename__ = "reviews"

    id         = db.Column(db.Integer, primary_key=True, autoincrement=True)
    isbn       = db.Column(db.String(20),  nullable=False, index=True)
    name       = db.Column(db.String(60),  nullable=False, default="Anonymous")
    stars      = db.Column(db.Integer,     nullable=False)
    comment    = db.Column(db.String(800), nullable=True,  default="")
    date       = db.Column(db.String(20),  nullable=False)
    created_at = db.Column(
        db.DateTime, nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    def __repr__(self):
        return f"<Review {self.id} isbn={self.isbn} stars={self.stars}>"

    def to_dict(self):
        """Serialize to a JSON-friendly dict (matches the old reviews.json format)."""
        return {
            "id":      self.id,
            "isbn":    self.isbn,
            "name":    self.name,
            "stars":   self.stars,
            "comment": self.comment,
            "date":    self.date,
        }
