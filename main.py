import streamlit as st
import sqlite3
import hashlib
import hmac
import os
import math
from urllib.parse import urlparse

st.set_page_config(page_title="Diploma Wala", page_icon="🎓", layout="wide")
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diploma_wala.db")
def db():
    return sqlite3.connect(DB, timeout=20)

with db() as c:
    c.execute("""CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
        branch TEXT NOT NULL, semester INTEGER NOT NULL, college TEXT NOT NULL)""")
    c.execute("""CREATE TABLE IF NOT EXISTS materials (
        id INTEGER PRIMARY KEY AUTOINCREMENT, branch TEXT, semester INTEGER,
        subject TEXT, category TEXT, title TEXT, pdf BLOB)""")
    c.execute("""CREATE TABLE IF NOT EXISTS classes (
        id INTEGER PRIMARY KEY AUTOINCREMENT, branch TEXT, semester INTEGER,
        title TEXT, url TEXT)""")

branches = ["Computer Science", "Civil","Mechanical ", "Electrical", "Electronics","Architecture","Instrumentation", "Interior Design","Leather and Footwear"]
categories = ["Notes", "Previous Year Papers", "Syllabus", "Important Questions",
              "Practical Files", "Viva Questions"]
semesters = list(range(1, 7))

def hash_password(password):
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000)
    return salt.hex() + ":" + digest.hex()

def verify(password, stored):
    try:
        salt, digest = stored.split(":")
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600000)
        return hmac.compare_digest(actual.hex(), digest)
    except (ValueError, TypeError):
        return False

def admin_ok(username, password):
    try:
        a = st.secrets["admin"]
        expected = str(a["password"])
        return (expected != "CHANGE_ADMIN_PASSWORD" and len(expected) >= 12
            and hmac.compare_digest(username.encode(), str(a["username"]).encode())
            and hmac.compare_digest(password.encode(), expected.encode()))
    except (KeyError, FileNotFoundError):
        return False

def safe_url(url):
    try:
        p = urlparse(url)
        return p.scheme == "https" and bool(p.hostname) and not p.username
    except ValueError:
        return False

st.markdown("""<style>
.hero {background:linear-gradient(120deg,#173b85,#2563eb,#0891b2);
padding:32px;border-radius:20px;color:white;margin-bottom:22px}
.hero h1,.hero p {color:white;margin:6px 0}
[data-testid="stMetric"] {border:1px solid #94a3b8; padding:16px;border-radius:14px}
.stButton button,.stDownloadButton button {border-radius:10px}
</style>""", unsafe_allow_html=True)

if "user" not in st.session_state:
    st.session_state.user = None
if not st.session_state.user:
    st.title("🎓 Diploma Wala")
    st.caption("Your Complete Diploma Learning Partner")
    tab1, tab2, tab3 = st.tabs(["Student Login", "Register", "Admin Login"])
    with tab1:
        with st.form("student_login"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Login")
        if submit:
            with db() as c:
                row = c.execute("SELECT id,name,password_hash FROM students WHERE email=?",
                                (email.strip().lower(),)).fetchone()
            if row and verify(password, row[2]):
                st.session_state.user = {"role":"student", "id":row[0], "name":row[1]}
                st.rerun()
            else:
                st.error("Invalid email or password.")
    with tab2:
        with st.form("register"):
            name = st.text_input("Full name")
            email2 = st.text_input("Student email")
            pw = st.text_input("New password (8+ characters)", type="password")
            branch = st.selectbox("Branch", branches)
            sem = st.selectbox("Semester", semesters)
            college = st.text_input("College")
            create = st.form_submit_button("Create account")
        if create:
            if not name.strip() or not college.strip() or "@" not in email2 or len(pw)<8:
                st.error("Fill all fields and use a password of at least 8 characters.")
            else:
                try:
                    with db() as c:
                        c.execute("INSERT INTO students(name,email,password_hash,branch,semester,college) VALUES(?,?,?,?,?,?)",
                            (name.strip(),email2.strip().lower(),hash_password(pw),branch,sem,college.strip()))
                    st.success("Account created. Use Student Login.")
                except sqlite3.IntegrityError:
                    st.error("Email already registered.")
    with tab3:
        with st.form("admin_login"):
            au = st.text_input("Admin username")
            ap = st.text_input("Admin password", type="password")
            go = st.form_submit_button("Admin Login")
        if go:
            if admin_ok(au, ap):
                st.session_state.user = {"role":"admin","name":"Admin"}
                st.rerun()
            else:
                st.error("Invalid credentials or admin not configured.")
    st.stop()

user = st.session_state.user
st.sidebar.title("🎓 Diploma Wala")
if user is not None:
    st.sidebar.write("Welcome, " + user["name"])
else:
    st.info("Please login to continue.")
    st.stop()
pages = ["Home", "Study Material", "Online Classes", "Attendance Calculator",
         "SGPA Calculator", "Scholarship", "Founder"]
if user["role"] == "admin":
    pages.append("Admin Panel")
menu = st.sidebar.radio("Main Menu", pages)
if st.sidebar.button("Logout"):
    st.session_state.user = None
    st.rerun()

if menu == "Home":
    st.markdown('<div class="hero"><h1>🎓 Diploma Wala</h1><p>Your Complete Diploma Learning Partner</p><p>Learn • Practice • Grow</p></div>', unsafe_allow_html=True)
    st.subheader("Student Services")
    cols = st.columns(3)
    for i, item in enumerate(["📚 Notes", "📝 Previous Papers", "📖 Syllabus",
                              "🎯 Important Questions", "🎥 Online Classes", "🎓 Scholarship"]):
        with cols[i % 3]:
            st.info(item)
    st.subheader("Explore Diploma Branches")
    for b in branches:
        st.write("• " + b)
    st.info("Use the sidebar to open Study Material and select your branch and semester.")

elif menu == "Study Material":
    st.title("📚 Study Material")
    branch = st.selectbox("Branch", branches)
    sem = st.selectbox("Semester", semesters)
    cat = st.selectbox("Material type", categories)
    search = st.text_input("Search subject or title").strip().lower()
    with db() as c:
        rows = c.execute("SELECT id,subject,title,pdf FROM materials WHERE branch=? AND semester=? AND category=? ORDER BY id DESC",
                         (branch,sem,cat)).fetchall()
    found = False
    for mid, subject, title, pdf in rows:
        if search not in ((subject or "")+" "+(title or "")).lower():
            continue
        found = True
        with st.container(border=True):
            st.subheader(title)
            st.write("Subject:", subject)
            st.download_button("Download PDF", pdf, file_name=f"material_{mid}.pdf",
                               mime="application/pdf", key=f"pdf_{mid}")
    if not found:
        st.info("No material uploaded for this selection yet.")

elif menu == "Online Classes":
    st.title("🎥 Online Classes")
    branch = st.selectbox("Branch", branches)
    sem = st.selectbox("Semester", semesters)
    with db() as c:
        rows = c.execute("SELECT title,url FROM classes WHERE branch=? AND semester=? ORDER BY id DESC",
                         (branch,sem)).fetchall()
    if not rows:
        st.info("No classes added yet.")
    for title, url in rows:
        if safe_url(url):
            st.link_button(title, url)

elif menu == "Attendance Calculator":
    st.title("📊 Attendance Calculator")
    total = st.number_input("Total classes", min_value=1, value=100)
    present = st.number_input("Classes attended", min_value=0, max_value=int(total), value=0)
    target = st.number_input("Target %", min_value=1, max_value=100, value=75)
    pct = present / total * 100
    st.metric("Current attendance", f"{pct:.2f}%")
    st.progress(pct/100)
    if pct >= target:
        st.success("Target achieved!")
    elif target == 100:
        st.warning("100% cannot be reached after missing a class.")
    else:
        needed = max(0, math.ceil((target*total-100*present)/(100-target)))
        st.info(f"Attend {needed} more consecutive classes to reach the target.")

elif menu == "SGPA Calculator":
    st.title("📈 SGPA Calculator")
    n = st.number_input("Number of subjects", min_value=1, max_value=20, value=5)
    points = credits = 0
    for i in range(int(n)):
        st.write(f"Subject {i+1}")
        a,b = st.columns(2)
        credit = a.number_input("Credits", min_value=0, value=3, key=f"credit{i}")
        grade = b.number_input("Grade point", min_value=0.0, max_value=10.0, value=8.0, key=f"grade{i}")
        points += credit*grade
        credits += credit
    if credits:
        st.metric("SGPA", f"{points/credits:.2f}")
    else:
        st.warning("Enter at least one positive credit.")

elif menu == "Scholarship":
    st.title("🎓 Scholarship")
    st.link_button("National Scholarship Portal", "https://scholarships.gov.in/")
    st.link_button("UP Scholarship", "https://scholarship.up.gov.in/")
    st.link_button("AICTE", "https://www.aicte-india.org/")
    st.info("Check eligibility and deadlines on the official portals.")

elif menu == "Founder":
        st.title("Founder & Developer")
        st.image("founder.jpeg", width=200)
        st.header("Akeeluddin Ansari")
        st.write("Founder of Diploma Wala")
        st.write("B.Tech Student – Electronics and Communication Engineering")
        st.write("Aligarh Muslim University (AMU)")
        st.write("Location: Shahjahanpur, Uttar Pradesh")
        st.subheader("Vision")
        st.write("To make quality education and study resources accessible to every Diploma student.")

elif menu == "Admin Panel" and user["role"] == "admin":
    st.title("⚙️ Admin Panel")
    tab1, tab2, tab3 = st.tabs(["Upload PDF", "Add Class", "Manage"])
    with tab1:
        with st.form("upload"):
            b = st.selectbox("Branch", branches)
            s = st.selectbox("Semester", semesters)
            subject = st.text_input("Subject")
            cat = st.selectbox("Category", categories)
            title = st.text_input("Title")
            pdf = st.file_uploader("PDF", type=["pdf"])
            save = st.form_submit_button("Save PDF")
        if save:
            if not subject.strip() or not title.strip() or pdf is None:
                st.error("Complete all fields.")
            else:
                data = pdf.getvalue()
                if not data.startswith(b"%PDF-"):
                    st.error("Please upload a valid PDF.")
                else:
                    with db() as c:
                        c.execute("INSERT INTO materials(branch,semester,subject,category,title,pdf) VALUES(?,?,?,?,?,?)",
                                  (b,s,subject.strip(),cat,title.strip(),data))
                    st.success("PDF saved.")
    with tab2:
        with st.form("class"):
            b = st.selectbox("Branch", branches)
            s = st.selectbox("Semester", semesters)
            title = st.text_input("Class title")
            url = st.text_input("HTTPS class link")
            save = st.form_submit_button("Save class")
        if save:
            if not title.strip() or not safe_url(url):
                st.error("Enter a title and valid HTTPS link.")
            else:
                with db() as c:
                    c.execute("INSERT INTO classes(branch,semester,title,url) VALUES(?,?,?,?)",
                              (b,s,title.strip(),url))
                st.success("Class saved.")
    with tab3:
        with db() as c:
            mats = c.execute("SELECT id,title,branch FROM materials ORDER BY id DESC").fetchall()
            cls = c.execute("SELECT id,title,branch FROM classes ORDER BY id DESC").fetchall()
        for mid,title,b in mats:
            st.write("PDF:",title,"—",b)
            if st.button("Delete PDF",key=f"delpdf{mid}"):
                with db() as c:
                    c.execute("DELETE FROM materials WHERE id=?",(mid,))
                st.rerun()
        for cid,title,b in cls:
            st.write("Class:",title,"—",b)
            if st.button("Delete class",key=f"delclass{cid}"):
                with db() as c:
                    c.execute("DELETE FROM classes WHERE id=?",(cid,))
                st.rerun()

st.divider()
st.caption("© Diploma Wala | Founder: Akeeluddin Ansari")
