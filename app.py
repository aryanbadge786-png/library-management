"""Library Management System - dark-mode Streamlit UI with bold type

Run with:  streamlit run library_app_dark.py
Needs a recent Streamlit (1.40+):  pip install -U streamlit
Uses the same library.json as the console version.
"""

import json
import random
import string
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

DB_FILE = Path("library.json")
FMT = "%Y-%m-%d %H:%M:%S"
LOAN_DAYS = 14  # due date = borrow date + LOAN_DAYS (computed, not stored)


# ---------- data ----------
def load_data():
    data = {"books": [], "members": []}
    if DB_FILE.exists() and DB_FILE.read_text().strip():
        data = json.loads(DB_FILE.read_text())
    data.setdefault("books", [])
    data.setdefault("members", [])
    return data


def save_data(data):
    DB_FILE.write_text(json.dumps(data, indent=4, default=str))


def gen_id(prefix):
    return f"{prefix}-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=5))


def now():
    return datetime.now().strftime(FMT)


def parse(ts):
    try:
        return datetime.strptime(ts, FMT)
    except (TypeError, ValueError):
        return datetime.now()


def all_loans(members):
    today = datetime.now().date()
    loans = []
    for m in members:
        for idx, b in enumerate(m.get("borowed", [])):
            due = parse(b.get("borrow_on")) + timedelta(days=LOAN_DAYS)
            loans.append({
                "member": m["name"], "member_id": m["id"], "index": idx,
                "book_id": b["book_id"], "title": b["title"],
                "borrowed": b.get("borrow_on", ""), "due": due.strftime("%Y-%m-%d"),
                "days_left": (due.date() - today).days,
            })
    return loans


def status(days):
    return "🔴 Overdue" if days < 0 else "🟠 Due soon" if days <= 3 else "🟢 On time"


def done(message, icon="✅"):
    st.session_state["flash"] = (message, icon)
    st.rerun()


# ---------- look and feel ----------
st.set_page_config(page_title="Library Management System", page_icon="📚", layout="wide")
THEME = """[theme]
base = "dark"
primaryColor = "#F5B544"
backgroundColor = "#0D1220"
secondaryBackgroundColor = "#151C2E"
textColor = "#F3F5FA"
font = "sans serif"
"""
CONFIG = Path(".streamlit/config.toml")
if not CONFIG.exists():
    CONFIG.parent.mkdir(exist_ok=True)
    CONFIG.write_text(THEME)
    st.warning("Dark theme file created at .streamlit/config.toml. Stop the app and run it again once to apply it.")
elif st.get_option("theme.base") != "dark":
    st.warning('Set base = "dark" under [theme] in .streamlit/config.toml, then restart the app.')

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wght@800;900&family=Manrope:wght@600;700;800&display=swap');
:root { --bg:#0D1220; --panel:#151C2E; --line:#2A3452; --muted:#A3AEC7; --accent:#F5B544; --bad:#FF6B6B; }
.stApp { background:var(--bg); color:#F3F5FA; }
.stApp, .stApp p, .stApp label, .stApp li, .stApp input, .stApp textarea, .stApp button, .stTabs [role="tab"] {
    font-family:'Manrope', system-ui, sans-serif; font-weight:700 !important; }
#MainMenu, footer { visibility:hidden; }
h1, h2, h3 { font-family:'Archivo', 'Arial Black', sans-serif !important; font-weight:900 !important;
    color:#fff !important; letter-spacing:-0.02em; }
h2 { font-size:2.6rem !important; }
section[data-testid="stSidebar"] { background:var(--panel); border-right:1px solid var(--line); }
.brand { font-family:'Archivo', 'Arial Black', sans-serif; font-size:1.7rem; font-weight:900; color:#fff; }
.brand-sub { color:var(--muted); font-weight:700; margin-bottom:.5rem; }
.kpi { background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:16px 18px; }
.kpi span { display:block; color:var(--muted); font-size:.9rem; font-weight:700; }
.kpi b { display:block; font-family:'Archivo', 'Arial Black', sans-serif; font-weight:900;
    font-size:2.8rem; line-height:1.1; color:#fff; }
.kpi small { color:var(--muted); font-weight:600; }
.kpi.warn b { color:var(--accent); } .kpi.bad b { color:var(--bad); }
div[data-baseweb="input"], div[data-baseweb="select"] > div, div[data-baseweb="textarea"] {
    background:var(--panel) !important; border-color:var(--line) !important; }
button[kind="primary"], button[data-testid="stBaseButton-primary"] {
    background:var(--accent) !important; border-color:var(--accent) !important; }
button[kind="primary"] p, button[data-testid="stBaseButton-primary"] p { color:#1A1203 !important; font-weight:800 !important; }
button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover { filter:brightness(1.1); }
.stTabs [aria-selected="true"] { color:var(--accent) !important; }
</style>
""", unsafe_allow_html=True)


def kpi(label, value, note="", tone=""):
    st.markdown(
        f'<div class="kpi {tone}"><span>{label}</span><b>{value}</b><small>{note}</small></div>',
        unsafe_allow_html=True,
    )


def header(title, subtitle):
    st.markdown(f"## {title}")
    st.caption(subtitle)


# ---------- dialogs ----------
@st.dialog("Add a book")
def add_book_dialog():
    title = st.text_input("Title")
    author = st.text_input("Author")
    copies = st.number_input("Copies", min_value=1, value=1, step=1)
    if st.button("Save book", type="primary"):
        if not title.strip() or not author.strip():
            st.error("Enter both a title and an author.")
            return
        d = load_data()
        book = {"id": gen_id("B"), "title": title.strip(), "author": author.strip(),
                "total_copies": int(copies), "available_copies": int(copies), "added_on": now()}
        d["books"].append(book)
        save_data(d)
        done(f"Added {book['title']} ({book['id']})")


@st.dialog("Add a member")
def add_member_dialog():
    name = st.text_input("Name")
    email = st.text_input("Email")
    if st.button("Save member", type="primary"):
        if not name.strip():
            st.error("Enter the member's name.")
            return
        if "@" not in email:
            st.error("Enter a valid email address.")
            return
        d = load_data()
        member = {"id": gen_id("M"), "name": name.strip(), "email": email.strip(), "borowed": []}
        d["members"].append(member)
        save_data(d)
        done(f"Added {member['name']} ({member['id']})")


# ---------- load + sidebar ----------
data = load_data()
books, members = data["books"], data["members"]
loans = all_loans(members)

PAGES = {"Dashboard": "📊", "Catalog": "📖", "Members": "👥", "Circulation": "🔁"}
with st.sidebar:
    st.markdown('<div class="brand">📚 Library</div><div class="brand-sub">Staff console</div>',
                unsafe_allow_html=True)
    page = st.radio("Menu", list(PAGES), format_func=lambda p: f"{PAGES[p]}  {p}",
                    label_visibility="collapsed")
    st.divider()
    st.caption(f"Loan period: {LOAN_DAYS} days  \nData file: {DB_FILE.name}")

if flash := st.session_state.pop("flash", None):
    st.toast(flash[0], icon=flash[1])


# ---------- Dashboard ----------
if page == "Dashboard":
    header("Dashboard", "What is on loan, what is due, and what needs attention today.")
    overdue = [l for l in loans if l["days_left"] < 0]
    total = sum(b["total_copies"] for b in books)
    avail = sum(b["available_copies"] for b in books)

    cols = st.columns(5)
    with cols[0]: kpi("Titles", len(books), f"{total} copies in total")
    with cols[1]: kpi("Available", avail, "ready to lend")
    with cols[2]: kpi("On loan", len(loans), "copies checked out")
    with cols[3]: kpi("Overdue", len(overdue), "past the due date", "bad" if overdue else "")
    with cols[4]: kpi("Members", len(members), "registered")

    st.write("")
    left, right = st.columns([3, 2])
    with left:
        st.subheader("Needs attention")
        urgent = sorted((l for l in loans if l["days_left"] <= 3), key=lambda l: l["days_left"])
        if urgent:
            st.dataframe(
                [{"Status": status(l["days_left"]), "Book": l["title"], "Member": l["member"],
                  "Due": l["due"]} for l in urgent],
                hide_index=True,
            )
        else:
            st.success("Nothing is overdue or due in the next 3 days.")
    with right:
        st.subheader("Most borrowed right now")
        counts = Counter(l["title"] for l in loans)
        if counts:
            st.bar_chart(pd.Series(dict(counts.most_common(8))), color="#F5B544")
        else:
            st.info("No active loans yet. Check a book out from Circulation.")

    st.subheader("Recently added books")
    if books:
        st.dataframe(
            [{"ID": b["id"], "Title": b["title"], "Author": b["author"],
              "Added": b.get("added_on", "")[:10]} for b in reversed(books[-5:])],
            hide_index=True,
        )
    else:
        st.info("The catalog is empty. Add the first book from Catalog.")


# ---------- Catalog ----------
elif page == "Catalog":
    header("Catalog", "Search the collection, adjust copies, and add new titles.")
    c1, c2, c3 = st.columns([4, 2, 1.3], vertical_alignment="bottom")
    q = c1.text_input("Search", placeholder="Search by title, author or ID").strip().lower()
    mode = c2.selectbox("Show", ["All books", "Available", "Out of stock"])
    if c3.button("Add book", type="primary", icon="➕"):
        add_book_dialog()

    rows = []
    for b in books:
        if q and q not in f"{b['id']} {b['title']} {b['author']}".lower():
            continue
        if mode == "Available" and b["available_copies"] <= 0:
            continue
        if mode == "Out of stock" and b["available_copies"] > 0:
            continue
        pct = round(100 * b["available_copies"] / b["total_copies"]) if b["total_copies"] else 0
        rows.append({"ID": b["id"], "Title": b["title"], "Author": b["author"],
                     "Availability": pct, "Available": b["available_copies"],
                     "Total": b["total_copies"], "Added": b.get("added_on", "")[:10]})

    if not books:
        st.info("The catalog is empty. Select Add book to create the first title.")
    elif not rows:
        st.warning("No books match your search. Try a different keyword or filter.")
    else:
        df = pd.DataFrame(rows)
        event = st.dataframe(
            df, hide_index=True, on_select="rerun", selection_mode="single-row",
            column_config={"Availability": st.column_config.ProgressColumn(
                "Availability", min_value=0, max_value=100, format="%d%%")},
        )
        st.caption(f"{len(rows)} of {len(books)} books. Select a row to manage it.")

        if event.selection.rows:
            book = next(b for b in books if b["id"] == df.iloc[event.selection.rows[0]]["ID"])
            out = book["total_copies"] - book["available_copies"]
            with st.container(border=True):
                st.subheader(book["title"])
                st.caption(f"by {book['author']}  ·  {book['id']}  ·  {out} on loan")
                a, b_, c = st.columns([2, 1.2, 1.2], vertical_alignment="bottom")
                floor = max(out, 1)
                total_new = a.number_input("Total copies", min_value=floor,
                                           value=max(book["total_copies"], floor),
                                           key=f"copies_{book['id']}")
                if b_.button("Update copies", key=f"upd_{book['id']}"):
                    book["available_copies"] += int(total_new) - book["total_copies"]
                    book["total_copies"] = int(total_new)
                    save_data(data)
                    done(f"Updated copies for {book['title']}")
                if c.button("Delete book", key=f"del_{book['id']}", disabled=out > 0,
                            help="Check in every copy before deleting." if out else None):
                    books.remove(book)
                    save_data(data)
                    done(f"Deleted {book['title']}", "🗑️")


# ---------- Members ----------
elif page == "Members":
    header("Members", "Find a member, review their loans, and register new members.")
    c1, c2 = st.columns([6, 1.5], vertical_alignment="bottom")
    q = c1.text_input("Search", placeholder="Search by name, email or ID").strip().lower()
    if c2.button("Add member", type="primary", icon="➕"):
        add_member_dialog()

    rows = []
    for m in members:
        if q and q not in f"{m['id']} {m['name']} {m['email']}".lower():
            continue
        mine = [l for l in loans if l["member_id"] == m["id"]]
        rows.append({"ID": m["id"], "Name": m["name"], "Email": m["email"],
                     "Loans": len(mine), "Overdue": sum(l["days_left"] < 0 for l in mine)})

    if not members:
        st.info("No members yet. Select Add member to register the first one.")
    elif not rows:
        st.warning("No members match your search.")
    else:
        df = pd.DataFrame(rows)
        event = st.dataframe(df, hide_index=True, on_select="rerun", selection_mode="single-row")
        st.caption(f"{len(rows)} of {len(members)} members. Select a row to see their loans.")

        if event.selection.rows:
            member = next(m for m in members if m["id"] == df.iloc[event.selection.rows[0]]["ID"])
            mine = [l for l in loans if l["member_id"] == member["id"]]
            with st.container(border=True):
                st.subheader(member["name"])
                st.caption(f"{member['email']}  ·  {member['id']}")
                if mine:
                    st.dataframe(
                        [{"Status": status(l["days_left"]), "Book": l["title"],
                          "Borrowed": l["borrowed"][:10], "Due": l["due"]} for l in mine],
                        hide_index=True,
                    )
                else:
                    st.info("This member has no books on loan.")
                if st.button("Delete member", key=f"delm_{member['id']}", disabled=bool(mine),
                             help="Check in all loans before deleting." if mine else None):
                    members.remove(member)
                    save_data(data)
                    done(f"Deleted {member['name']}", "🗑️")


# ---------- Circulation ----------
elif page == "Circulation":
    header("Circulation", "Check books out to members and check them back in.")
    tab_out, tab_in = st.tabs(["Check out", "Check in"])

    with tab_out:
        available = {b["id"]: b for b in books if b["available_copies"] > 0}
        by_member = {m["id"]: m for m in members}
        if not members:
            st.info("Add a member before checking out books.")
        elif not available:
            st.info("No copies are available right now.")
        else:
            c1, c2 = st.columns(2)
            member_id = c1.selectbox("Member", list(by_member),
                                     format_func=lambda i: f"{by_member[i]['name']} ({i})")
            book_id = c2.selectbox(
                "Book", list(available),
                format_func=lambda i: f"{available[i]['title']} - {available[i]['available_copies']} available")
            due = datetime.now() + timedelta(days=LOAN_DAYS)
            st.caption(f"Due back on {due:%d %b %Y}.")
            if st.button("Check out", type="primary"):
                member, book = by_member[member_id], available[book_id]
                member.setdefault("borowed", []).append(
                    {"book_id": book["id"], "title": book["title"], "borrow_on": now()})
                book["available_copies"] -= 1
                save_data(data)
                done(f"{book['title']} checked out to {member['name']}")

    with tab_in:
        holders = {m["id"]: m for m in members if m.get("borowed")}
        if not holders:
            st.info("No books are on loan right now.")
        else:
            member_id = st.selectbox("Member", list(holders), key="return_member",
                                     format_func=lambda i: f"{holders[i]['name']} ({i})")
            member = holders[member_id]
            mine = [l for l in loans if l["member_id"] == member_id]
            picked = st.multiselect(
                "Books to check in", [l["index"] for l in mine],
                format_func=lambda i: next(
                    f"{l['title']} - {status(l['days_left'])}, due {l['due']}" for l in mine if l["index"] == i),
            )
            if st.button("Check in selected", type="primary", disabled=not picked):
                for i in sorted(picked, reverse=True):
                    entry = member["borowed"].pop(i)
                    for b in books:
                        if b["id"] == entry["book_id"]:
                            b["available_copies"] += 1
                            break
                save_data(data)
                done(f"{len(picked)} book(s) checked in from {member['name']}")