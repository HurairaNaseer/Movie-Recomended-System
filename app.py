"""
CineMatch - Movie Recommendation Frontend
-------------------------------------------
A cinema-marquee themed Streamlit UI for the FastAPI recommendation backend.

Run the API first:
    uvicorn main:app --host 0.0.0.0 --port 8000

Then:
    streamlit run app.py

Optional: add a free TMDB API key to show real movie posters.
Get one at https://www.themoviedb.org/settings/api, then create
frontend/.streamlit/secrets.toml with:
    TMDB_API_KEY = "your_key_here"
Without a key, styled placeholder posters are shown instead.
"""

import hashlib

import requests
import streamlit as st

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
def _get_secret(name: str, default: str = "") -> str:
    try:
        return st.secrets[name]
    except (FileNotFoundError, KeyError, st.errors.StreamlitSecretNotFoundError):
        return default


API_BASE_URL = _get_secret("API_BASE_URL", "http://127.0.0.1:8000")
TMDB_API_KEY = _get_secret("TMDB_API_KEY", "")
TMDB_IMG_BASE = "https://image.tmdb.org/t/p/w500"

st.set_page_config(page_title="CineMatch", page_icon="🎬", layout="wide", initial_sidebar_state="expanded")

if "selected_title" not in st.session_state:
    st.session_state.selected_title = ""

# ---------------------------------------------------------------------------
# Theme: cinema marquee at night — gold bulb border, velvet accents,
# film-perforated ticket cards.
# ---------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&display=swap');

:root {
    --bg: #0b0a12;
    --surface: #171420;
    --surface-2: #1e1a2b;
    --gold: #e8b84b;
    --gold-soft: #f4d37a;
    --velvet: #d6304a;
    --cream: #f5f1e8;
    --muted: #9b96ac;
    --border: rgba(232,184,75,0.18);
}

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

.stApp {
    background: radial-gradient(ellipse 120% 60% at 50% -10%, #241c33 0%, #0b0a12 55%, #050409 100%);
    color: var(--cream);
}

#MainMenu, footer, header { visibility: hidden; }

/* ---------- Hero / Marquee ---------- */
.marquee-frame {
    position: relative;
    border: 2px solid var(--gold);
    border-radius: 6px;
    padding: 2.6rem 2rem 2.2rem;
    margin-bottom: 1.8rem;
    text-align: center;
    background: linear-gradient(180deg, rgba(232,184,75,0.06), transparent 60%);
    box-shadow: 0 0 40px rgba(232,184,75,0.08), inset 0 0 30px rgba(232,184,75,0.04);
    overflow: hidden;
}
.bulb-row { position: absolute; left: 10px; right: 10px; display: flex; justify-content: space-between; }
.bulb-row.top { top: 8px; } .bulb-row.bottom { bottom: 8px; }
.bulb {
    width: 7px; height: 7px; border-radius: 50%;
    background: var(--gold-soft);
    box-shadow: 0 0 6px 2px rgba(244,211,122,0.7);
    animation: twinkle 1.8s ease-in-out infinite;
}
@keyframes twinkle {
    0%, 100% { opacity: 0.25; box-shadow: 0 0 2px 1px rgba(244,211,122,0.3); }
    50% { opacity: 1; box-shadow: 0 0 8px 3px rgba(244,211,122,0.9); }
}
.marquee-title {
    font-family: 'Bebas Neue', sans-serif;
    font-size: 4.2rem;
    letter-spacing: 0.14em;
    color: var(--gold-soft);
    margin: 0.2rem 0 0.1rem;
    text-shadow: 0 0 12px rgba(232,184,75,0.55), 0 0 28px rgba(232,184,75,0.25);
    animation: flicker 5s infinite;
}
@keyframes flicker {
    0%, 19%, 21%, 23%, 100% { opacity: 1; }
    20%, 22% { opacity: 0.72; }
}
.marquee-sub {
    font-family: 'JetBrains Mono', monospace;
    letter-spacing: 0.24em;
    text-transform: uppercase;
    font-size: 0.78rem;
    color: var(--muted);
}

/* ---------- Search field ---------- */
div[data-testid="stTextInput"] input {
    background: var(--surface) !important;
    border: 1.5px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--cream) !important;
    font-size: 1rem !important;
    padding: 0.7rem 1rem !important;
}
div[data-testid="stTextInput"] input:focus {
    border-color: var(--gold) !important;
    box-shadow: 0 0 0 3px rgba(232,184,75,0.15) !important;
}

/* ---------- Buttons ---------- */
div[data-testid="stButton"] button {
    background: linear-gradient(135deg, var(--gold), #c9932f) !important;
    color: #16130c !important;
    border: none !important;
    border-radius: 6px !important;
    font-weight: 700 !important;
    letter-spacing: 0.03em;
    padding: 0.55rem 1.4rem !important;
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}
div[data-testid="stButton"] button:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 18px rgba(232,184,75,0.35);
}

/* small "similar" links under cards */
.similar-btn button {
    background: transparent !important;
    color: var(--gold-soft) !important;
    border: 1px solid var(--border) !important;
    font-size: 0.78rem !important;
    padding: 0.3rem 0.8rem !important;
    width: 100%;
}
.similar-btn button:hover { border-color: var(--gold) !important; box-shadow: none !important; }

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #120f1a, #0b0a12);
    border-right: 1px solid var(--border);
}
section[data-testid="stSidebar"] * { color: var(--cream); }

/* ---------- Section headers ---------- */
.section-heading {
    font-family: 'Bebas Neue', sans-serif;
    font-size: 1.9rem;
    letter-spacing: 0.06em;
    color: var(--gold-soft);
    border-bottom: 1px solid var(--border);
    padding-bottom: 0.4rem;
    margin: 1.6rem 0 1.2rem;
}

/* ---------- Ticket-stub movie card ---------- */
.movie-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
    opacity: 0;
    animation: cardIn 0.5s ease forwards;
    transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
    margin-bottom: 0.5rem;
}
.movie-card:hover {
    transform: translateY(-8px) scale(1.015);
    border-color: var(--gold);
    box-shadow: 0 16px 32px rgba(0,0,0,0.5), 0 0 24px rgba(232,184,75,0.18);
}
@keyframes cardIn {
    from { opacity: 0; transform: translateY(16px); }
    to { opacity: 1; transform: translateY(0); }
}
.poster-wrap {
    position: relative; width: 100%; aspect-ratio: 2 / 3; overflow: hidden; background: var(--surface-2);
    display: block; text-decoration: none; cursor: pointer;
}
.poster-wrap img { width: 100%; height: 100%; object-fit: cover; display: block; transition: transform 0.4s ease; }
.movie-card:hover .poster-wrap img { transform: scale(1.06); }
.poster-fallback {
    width: 100%; height: 100%; display: flex; align-items: center; justify-content: center;
    flex-direction: column; text-align: center; padding: 1rem;
    font-family: 'Bebas Neue', sans-serif; font-size: 1.3rem; color: rgba(255,255,255,0.92);
    letter-spacing: 0.03em; line-height: 1.15;
}
.reel-icon { font-size: 1.6rem; opacity: 0.85; margin-bottom: 0.4rem; }

.rating-stamp {
    position: absolute; top: 8px; right: 8px;
    background: rgba(11,10,18,0.82);
    border: 1.5px solid var(--gold);
    color: var(--gold-soft);
    font-family: 'JetBrains Mono', monospace;
    font-weight: 700;
    font-size: 0.72rem;
    border-radius: 50%;
    width: 36px; height: 36px;
    display: flex; align-items: center; justify-content: center;
}
.match-badge {
    position: absolute; bottom: 8px; left: 8px;
    background: rgba(214,48,74,0.88);
    color: var(--cream);
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.66rem; font-weight: 700;
    padding: 3px 8px; border-radius: 4px; letter-spacing: 0.04em;
}

.ticket-perf {
    height: 10px;
    background: radial-gradient(circle 4px at 8px 5px, var(--bg) 99%, transparent 100%) repeat-x;
    background-size: 16px 10px;
    background-color: var(--surface);
}

.card-body { padding: 0.7rem 0.8rem 0.5rem; }
.card-title {
    font-weight: 700; font-size: 0.92rem; color: var(--cream);
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.card-genres {
    font-size: 0.72rem; color: var(--muted); margin-top: 2px;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.tmdb-link {
    display: inline-block; margin-top: 6px;
    font-family: 'JetBrains Mono', monospace; font-size: 0.66rem; letter-spacing: 0.03em;
    color: var(--gold); text-decoration: none; border-bottom: 1px dotted var(--gold);
    transition: color 0.15s ease, border-color 0.15s ease;
}
.tmdb-link:hover { color: var(--gold-soft); border-color: var(--gold-soft); }

/* ---------- Now-showing strip for the searched movie ---------- */
.hero-strip {
    display: flex; gap: 1.2rem; align-items: center;
    background: var(--surface); border: 1px solid var(--border);
    border-radius: 10px; padding: 1rem 1.4rem; margin-bottom: 0.5rem;
}
.hero-poster { width: 64px; height: 96px; border-radius: 6px; object-fit: cover; flex-shrink: 0; }
.hero-poster-fallback {
    width: 64px; height: 96px; border-radius: 6px; flex-shrink: 0;
    display: flex; align-items: center; justify-content: center;
    font-family: 'Bebas Neue', sans-serif; font-size: 0.85rem; text-align: center; color: white;
}
.hero-text-title { font-family: 'Bebas Neue', sans-serif; font-size: 1.5rem; color: var(--gold-soft); letter-spacing: 0.03em; }
.hero-text-sub { font-family: 'JetBrains Mono', monospace; font-size: 0.7rem; color: var(--muted); letter-spacing: 0.08em; text-transform: uppercase; }

/* ---------- Empty state ---------- */
.empty-state {
    text-align: center; padding: 3rem 1rem; color: var(--muted);
    border: 1px dashed var(--border); border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# API helpers
# ---------------------------------------------------------------------------
@st.cache_data(ttl=300, show_spinner=False)
def api_health():
    try:
        r = requests.get(f"{API_BASE_URL}/health", timeout=5)
        r.raise_for_status()
        return r.json()
    except requests.RequestException:
        return None


@st.cache_data(ttl=60, show_spinner=False)
def api_search(query: str, limit: int = 8):
    if not query:
        return []
    try:
        r = requests.get(f"{API_BASE_URL}/search", params={"q": query, "limit": limit}, timeout=5)
        r.raise_for_status()
        return r.json().get("results", [])
    except requests.RequestException:
        return []


@st.cache_data(ttl=300, show_spinner=False)
def api_recommend(title: str, n: int = 12):
    try:
        r = requests.get(f"{API_BASE_URL}/recommend/{title}", params={"n": n}, timeout=10)
        if r.status_code == 404:
            return {"error": r.json().get("detail", "Movie not found.")}
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        return {"error": f"Could not reach the API at {API_BASE_URL} ({e})"}


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_tmdb_info(title: str):
    """Look up a movie on TMDB. Returns {"poster_url": str|None, "link": str}.

    If a TMDB API key is configured and the movie is found, links straight to
    its TMDB page (and returns the real poster). Otherwise falls back to a
    TMDB search-by-title link, which works with no API key at all.
    """
    search_link = "https://www.themoviedb.org/search?query=" + requests.utils.quote(title)
    info = {"poster_url": None, "link": search_link}

    if not TMDB_API_KEY:
        return info

    try:
        r = requests.get(
            "https://api.themoviedb.org/3/search/movie",
            params={"api_key": TMDB_API_KEY, "query": title},
            timeout=4,
        )
        r.raise_for_status()
        results = r.json().get("results", [])
        if results:
            movie_id = results[0].get("id")
            if movie_id:
                info["link"] = f"https://www.themoviedb.org/movie/{movie_id}"
            if results[0].get("poster_path"):
                info["poster_url"] = TMDB_IMG_BASE + results[0]["poster_path"]
    except requests.RequestException:
        pass

    return info


def gradient_for(title: str) -> str:
    """Deterministic gold/velvet-toned gradient so fallback posters still feel on-brand."""
    hue = int(hashlib.md5(title.encode()).hexdigest(), 16) % 360
    return f"linear-gradient(160deg, hsl({hue},45%,22%), hsl({(hue + 40) % 360},55%,12%))"


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🎟️ Control Booth")
    health = api_health()
    if health:
        st.success(f"API online · {health['total_movies']:,} titles")
    else:
        st.error(f"API unreachable at `{API_BASE_URL}`")
        st.caption("Start it with:\n```\nuvicorn main:app --port 8000\n```")

    if not TMDB_API_KEY:
        st.info("No TMDB key set — showing styled placeholder posters.\n\nAdd `TMDB_API_KEY` to `.streamlit/secrets.toml` for real artwork.")

    st.divider()
    num_results = st.slider("Recommendations to show", 4, 24, 12)
    st.divider()
    st.caption("CineMatch · FastAPI + Streamlit")


# ---------------------------------------------------------------------------
# Hero / Marquee
# ---------------------------------------------------------------------------
bulbs_top = "".join(f'<div class="bulb" style="animation-delay:{(i % 7) * 0.25}s"></div>' for i in range(18))
bulbs_bottom = "".join(f'<div class="bulb" style="animation-delay:{((i + 3) % 7) * 0.25}s"></div>' for i in range(18))

st.markdown(f"""
<div class="marquee-frame">
    <div class="bulb-row top">{bulbs_top}</div>
    <div class="bulb-row bottom">{bulbs_bottom}</div>
    <div class="marquee-title">CINEMATCH</div>
    <div class="marquee-sub">Now Showing &nbsp;·&nbsp; Movies Picked Just For You</div>
</div>
""", unsafe_allow_html=True)

search_col, btn_col = st.columns([5, 1])
with search_col:
    query = st.text_input("Search a movie", placeholder="Type a title... e.g. Inception", label_visibility="collapsed")
with btn_col:
    search_clicked = st.button("🔍 Search", use_container_width=True)

chosen_title = None
if query:
    suggestions = api_search(query, limit=8)
    if suggestions:
        chosen_title = st.selectbox("Matching titles", options=suggestions, label_visibility="collapsed")
    else:
        st.markdown('<div class="empty-state">No matching titles — try a different spelling.</div>', unsafe_allow_html=True)

if search_clicked and chosen_title:
    st.session_state.selected_title = chosen_title

active_title = st.session_state.selected_title

# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------
if not active_title:
    st.markdown(
        '<div class="empty-state">🎬 Search for a movie above and hit <b>Search</b> to roll the film.</div>',
        unsafe_allow_html=True,
    )
else:
    placeholder = st.empty()
    placeholder.markdown(
        '<div class="empty-state">🎞️ Rolling the reel…</div>',
        unsafe_allow_html=True,
    )
    data = api_recommend(active_title, n=num_results)
    placeholder.empty()

    if not data:
        st.error("No response from the API.")
    elif "error" in data:
        st.error(data["error"])
    else:
        matched = data["matched_title"]
        hero_info = fetch_tmdb_info(matched)
        if hero_info["poster_url"]:
            poster_tag = f'<img class="hero-poster" src="{hero_info["poster_url"]}" alt="{matched}"/>'
        else:
            grad = gradient_for(matched)
            poster_tag = f'<div class="hero-poster-fallback" style="background:{grad};">🎞️</div>'

        st.markdown(f"""
        <div class="hero-strip">
            <a href="{hero_info['link']}" target="_blank" rel="noopener">{poster_tag}</a>
            <div>
                <div class="hero-text-sub">Because you watched</div>
                <div class="hero-text-title">{matched}</div>
                <a class="tmdb-link" href="{hero_info['link']}" target="_blank" rel="noopener">View on TMDB ↗</a>
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown(f'<div class="section-heading">🍿 Recommended For You ({data["count"]})</div>', unsafe_allow_html=True)

        results = data["results"]
        cols_per_row = 4
        for row_start in range(0, len(results), cols_per_row):
            row_items = results[row_start:row_start + cols_per_row]
            cols = st.columns(cols_per_row)
            for i, (col, movie) in enumerate(zip(cols, row_items)):
                delay = round(((row_start + i) % cols_per_row) * 0.08, 2)
                with col:
                    tmdb_info = fetch_tmdb_info(movie["title"])
                    rating = movie.get("vote_average")
                    similarity = movie.get("similarity")
                    rating_txt = f"{rating:.1f}" if rating is not None else "–"
                    match_txt = f"{similarity * 100:.0f}% MATCH" if similarity is not None else ""

                    if tmdb_info["poster_url"]:
                        poster_inner = f'<img src="{tmdb_info["poster_url"]}" alt="{movie["title"]}"/>'
                    else:
                        grad = gradient_for(movie["title"])
                        safe_title = movie["title"] if len(movie["title"]) < 40 else movie["title"][:37] + "…"
                        poster_inner = f'<div class="poster-fallback" style="background:{grad};"><div class="reel-icon">🎞️</div>{safe_title}</div>'

                    st.markdown(f"""
                    <div class="movie-card" style="animation-delay:{delay}s">
                        <a href="{tmdb_info['link']}" target="_blank" rel="noopener" class="poster-wrap">
                            {poster_inner}
                            <div class="rating-stamp">⭐{rating_txt}</div>
                            {f'<div class="match-badge">{match_txt}</div>' if match_txt else ''}
                        </a>
                        <div class="ticket-perf"></div>
                        <div class="card-body">
                            <div class="card-title" title="{movie['title']}">{movie['title']}</div>
                            <div class="card-genres">{movie.get('genres') or '—'}</div>
                            <a class="tmdb-link" href="{tmdb_info['link']}" target="_blank" rel="noopener">View on TMDB ↗</a>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    st.markdown('<div class="similar-btn">', unsafe_allow_html=True)
                    if st.button("More like this →", key=f"sim_{row_start}_{i}_{movie['title']}"):
                        st.session_state.selected_title = movie["title"]
                        st.rerun()
                    st.markdown('</div>', unsafe_allow_html=True)