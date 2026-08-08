/* script.js — Folio: live search, star picker, review submission */

// ── Helpers ──────────────────────────────────────────────────────────────────
function starsHtml(avg, total=5) {
  let h = '';
  for (let i=1; i<=total; i++)
    h += `<span class="star${i <= Math.round(avg) ? '' : ' off'}">★</span>`;
  return h;
}

function renderStars(avg, count) {
  const row = starsHtml(avg);
  return `<div class="stars-row">${row}</div><div class="review-count">${count} review${count===1?'':'s'}</div>`;
}

// ── Image fallback ───────────────────────────────────────────────────────────
function attachImgFallbacks() {
  document.querySelectorAll("img.book-img").forEach(img => {
    img.addEventListener("error", function () {
      const ph = this.closest(".book-cover")?.querySelector(".book-cover-placeholder");
      if (ph) { this.style.display="none"; ph.style.display="flex"; }
      else this.style.display="none";
    });
  });
}

// ── Stagger card animation ────────────────────────────────────────────────────
function staggerCards() {
  document.querySelectorAll(".book-card").forEach((card, i) => {
    card.style.opacity = "0";
    card.style.transform = "translateY(16px)";
    setTimeout(() => {
      card.style.transition = "opacity .4s ease, transform .4s ease, box-shadow .22s, transform .22s cubic-bezier(.4,0,.2,1)";
      card.style.opacity    = "1";
      card.style.transform  = "translateY(0)";
    }, 30 + i * 32);
  });
}

// ════════════════════════ LIVE SEARCH ════════════════════════════════════════
function initLiveSearch() {
  const input    = document.querySelector(".search-form input[name='q']");
  const dropdown = document.getElementById("searchDropdown");
  const clearBtn = document.querySelector(".search-clear");
  if (!input || !dropdown) return;

  let debounce = null;

  function showDropdown(html) {
    dropdown.innerHTML = html;
    dropdown.classList.add("active");
  }

  function hideDropdown() {
    dropdown.classList.remove("active");
  }

  async function doSearch(q) {
    if (!q || q.length < 2) { hideDropdown(); return; }
    showDropdown('<div class="dropdown-loading">Searching…</div>');
    try {
      const res  = await fetch(`/api/search?q=${encodeURIComponent(q)}`);
      const data = await res.json();
      if (!data.length) {
        showDropdown('<div class="dropdown-empty">No books found</div>');
        return;
      }
      const items = data.slice(0,8).map(b => {
        const stars = b.stats?.avg > 0
          ? `<span class="dropdown-stars">${'★'.repeat(Math.round(b.stats.avg))}${'☆'.repeat(5-Math.round(b.stats.avg))}</span>`
          : '';
        const thumb = b.image
          ? `<img class="dropdown-thumb" src="${b.image}" onerror="this.style.display='none'" alt=""/>`
          : `<div class="dropdown-thumb-ph">📖</div>`;
        return `<a class="dropdown-item" href="/book/${b.isbn}">
          ${thumb}
          <div class="dropdown-info">
            <div class="dropdown-title">${b.title}</div>
            <div class="dropdown-author">${b.author}${b.year ? ' · '+b.year : ''}</div>
          </div>
          ${stars}
        </a>`;
      }).join('');
      showDropdown(items);
    } catch(e) {
      hideDropdown();
    }
  }

  input.addEventListener("input", () => {
    clearTimeout(debounce);
    const q = input.value.trim();
    if (!q) { hideDropdown(); return; }
    debounce = setTimeout(() => doSearch(q), 280);
  });

  input.addEventListener("focus", () => {
    if (input.value.trim().length >= 2) doSearch(input.value.trim());
  });

  document.addEventListener("click", e => {
    if (!e.target.closest(".search-wrap")) hideDropdown();
  });

  // Clear button
  if (clearBtn) {
    clearBtn.addEventListener("click", () => {
      input.value = '';
      hideDropdown();
      input.focus();
    });
  }

  // Keyboard nav
  input.addEventListener("keydown", e => {
    if (e.key === "Escape") { hideDropdown(); input.blur(); }
    if (e.key === "Enter") {
      hideDropdown();
      input.closest("form").submit();
    }
  });
}

// ════════════════════════ STAR PICKER ════════════════════════════════════════
function initStarPicker() {
  const picker = document.querySelector(".star-picker");
  if (!picker) return;

  const stars = picker.querySelectorAll(".sp-star");
  const label = picker.querySelector(".star-picker-label");
  const input = document.getElementById("starValue");
  const labels = ["","Terrible","Poor","OK","Good","Excellent"];

  let selected = 0;

  function illuminate(n) {
    stars.forEach((s, i) => {
      s.classList.toggle("lit", i < n);
      s.textContent = i < n ? "★" : "☆";
    });
    if (label) label.textContent = n > 0 ? labels[n] : "Select rating";
  }

  stars.forEach((s, i) => {
    s.addEventListener("mouseenter", () => illuminate(i+1));
    s.addEventListener("mouseleave", () => illuminate(selected));
    s.addEventListener("click", () => {
      selected = i+1;
      if (input) input.value = selected;
      illuminate(selected);
    });
  });
}

// ════════════════════════ SUBMIT REVIEW ══════════════════════════════════════
function initReviewForm() {
  const form = document.getElementById("reviewForm");
  if (!form) return;

  form.addEventListener("submit", async e => {
    e.preventDefault();
    const isbn    = form.dataset.isbn;
    const name    = form.querySelector("#reviewerName").value.trim();
    const stars   = parseInt(form.querySelector("#starValue").value, 10);
    const comment = form.querySelector("#reviewComment").value.trim();
    const btn     = form.querySelector(".submit-review-btn");
    const success = form.querySelector(".review-success");

    if (!stars) { alert("Please select a star rating."); return; }
    if (!comment) { alert("Please write a comment."); return; }

    btn.disabled = true;
    btn.textContent = "Posting…";

    try {
      const res  = await fetch("/api/reviews", {
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body: JSON.stringify({ isbn, name, stars, comment })
      });
      const data = await res.json();

      if (data.ok) {
        // Prepend new review card
        prependReview(data.review);
        // Update rating summary
        updateRatingSummary(data.stats);
        // Show success
        if (success) success.classList.add("show");
        // Reset
        form.querySelector("#reviewerName").value  = "";
        form.querySelector("#reviewComment").value = "";
        form.querySelector("#starValue").value     = "0";
        // Reset star picker visuals
        form.querySelectorAll(".sp-star").forEach(s => { s.classList.remove("lit"); s.textContent="☆"; });
        const lbl = form.querySelector(".star-picker-label");
        if (lbl) lbl.textContent = "Select rating";
        setTimeout(() => success?.classList.remove("show"), 4000);
      }
    } catch(err) {
      alert("Something went wrong. Please try again.");
    }
    btn.disabled = false;
    btn.textContent = "Post Review";
  });
}

function prependReview(r) {
  const list = document.getElementById("reviewsList");
  if (!list) return;

  // Remove "no reviews" placeholder
  const ph = list.querySelector(".no-reviews");
  if (ph) ph.remove();

  const starsHtml = Array.from({length:5}, (_,i) =>
    `<span class="star${i < r.stars ? '' : ' off'}">★</span>`
  ).join('');

  const card = document.createElement("div");
  card.className = "review-card";
  card.style.animation = "fadeUp .4s ease both";
  card.innerHTML = `
    <div class="review-header">
      <div>
        <div class="reviewer-name">${escHtml(r.name)}</div>
        <div class="review-stars">${starsHtml}</div>
      </div>
      <div class="review-date">${r.date}</div>
    </div>
    <div class="review-text">${escHtml(r.comment)}</div>
  `;
  list.prepend(card);
}

function updateRatingSummary(stats) {
  const avgEl   = document.getElementById("avgScore");
  const starsEl = document.getElementById("summaryStars");
  const countEl = document.getElementById("reviewCount");
  if (avgEl)   avgEl.textContent  = stats.avg.toFixed(1);
  if (countEl) countEl.textContent = `${stats.count} review${stats.count===1?'':'s'}`;
  if (starsEl) starsEl.innerHTML  = starsHtml(stats.avg);
}

function escHtml(s) {
  return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

// ════════════════════════ SCROLL TO RESULTS ═══════════════════════════════════
function scrollToResults() {
  const el = document.getElementById("results");
  if (el) setTimeout(() => el.scrollIntoView({ behavior:"smooth", block:"start" }), 150);
}

// ═══════════════════════════ INIT ════════════════════════════════════════════
document.addEventListener("DOMContentLoaded", () => {
  attachImgFallbacks();
  staggerCards();
  initLiveSearch();
  initStarPicker();
  initReviewForm();
  scrollToResults();
});