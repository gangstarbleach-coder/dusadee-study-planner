import sqlite3
import calendar
from html import escape
from collections import defaultdict
from datetime import date, time, datetime
from pathlib import Path

import streamlit as st

# ----------------------------
# ตั้งค่าพื้นฐานของแอป
# ----------------------------
st.set_page_config(
    page_title="Study Planner | ผู้ช่วยจัดการการเรียน",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = Path(__file__).with_name("study_planner.db")

# ----------------------------
# ตกแต่งหน้าตา Dashboard
# ----------------------------
st.markdown(
    """
    <style>
    .stApp { background: #f3f6fc; }
    [data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3 { color: #172b4d; }
    [data-testid="stMain"], [data-testid="stHeader"] { background: #f3f6fc; color: #172b4d; }
    [data-testid="stSidebar"] { background: #142744; }
    [data-testid="stSidebar"] * { color: #ffffff !important; }
    .main-title { font-size: 2.2rem; font-weight: 800; color: #172b4d; }
    .sub-title { color: #526580; margin-bottom: 16px; }
    div[data-testid="stMetric"] { background: white; border: 1px solid #dce5f2; padding: 18px; border-radius: 18px; box-shadow: 0 4px 16px #1427440a; }
    [data-testid="stMetric"] * { color: #172b4d !important; }
    div.stButton > button { border-radius: 12px; font-weight: 600; }
    .planner-scroll { overflow-x: auto; padding-bottom: 8px; }
    .planner-grid { display: grid; grid-template-columns: repeat(7,minmax(125px,1fr)); gap: 8px; min-width: 930px; }
    .planner-head { background: #e1eaff; color: #234779; padding: 10px; text-align:center; border-radius: 10px; font-weight: 700; }
    .planner-cell { background: white; color: #172b4d; border: 1px solid #dce5f2; border-radius: 12px; padding: 10px; min-height: 110px; overflow-wrap:anywhere; }
    .planner-empty { background: #eaf0f8; }
    .planner-today { border: 2px solid #2563eb; }
    .planner-event { background: #e8efff; color: #234779; border-left: 3px solid #4778df; padding: 7px; border-radius: 7px; margin-top: 7px; font-size: .85rem; }
    .planner-done { background: #dcfce7; color: #166534; border-color: #16a34a; }
    .planner-late { background: #fee2e2; color: #991b1b; border-color: #dc2626; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ----------------------------
# ฐานข้อมูล SQLite
# ----------------------------
def get_connection():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def initialize_database():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS timetable (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT NOT NULL,
                day TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                room TEXT DEFAULT '',
                teacher TEXT DEFAULT ''
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS homework (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT NOT NULL,
                title TEXT NOT NULL,
                due_date TEXT NOT NULL,
                description TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'ยังไม่เสร็จ'
            )
            """
        )
        conn.commit()

def fetch_all(query, params=()):
    with get_connection() as conn:
        return conn.execute(query, params).fetchall()

def execute_query(query, params=()):
    with get_connection() as conn:
        conn.execute(query, params)
        conn.commit()

initialize_database()

DAYS = ["วันจันทร์", "วันอังคาร", "วันพุธ", "วันพฤหัสบดี",
        "วันศุกร์", "วันเสาร์", "วันอาทิตย์"]
STATUSES = ["ยังไม่เสร็จ", "กำลังทำ", "เสร็จแล้ว"]

def show_header(title, subtitle):
    st.markdown(f'<div class="main-title">{title}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sub-title">{subtitle}</div>', unsafe_allow_html=True)
    st.write("")

def format_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").strftime("%d/%m/%Y")
    except (ValueError, TypeError):
        return value

def get_homework_counts():
    rows = fetch_all("SELECT status, COUNT(*) FROM homework GROUP BY status")
    counts = {status: 0 for status in STATUSES}
    for status, amount in rows:
        counts[status] = amount
    return counts

MONTHS = ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน", "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"]

def render_grid(cells):
    headers = "".join(f'<div class="planner-head">{d}</div>' for d in DAYS)
    st.markdown('<div class="planner-scroll"><div class="planner-grid">' + headers + "".join(cells) + '</div></div>', unsafe_allow_html=True)

def render_timetable():
    rows = fetch_all("SELECT subject, day, start_time, end_time, room FROM timetable ORDER BY start_time")
    grouped = defaultdict(list)
    for subject, day, start, end, room in rows:
        grouped[day].append(f'<div class="planner-event"><b>{escape(subject)}</b><br>{escape(start)}–{escape(end)}<br>{escape(room or "ไม่ระบุห้อง")}</div>')
    render_grid([f'<div class="planner-cell">{"".join(grouped[d]) or "ไม่มีคาบเรียน"}</div>' for d in DAYS])

def render_calendar():
    today = date.today()
    if "calendar_month" not in st.session_state:
        st.session_state.calendar_month = today.replace(day=1)
    prev, center, nxt, reset = st.columns([1,4,1,1])
    current = st.session_state.calendar_month
    if prev.button("◀", key="prev_month"):
        st.session_state.calendar_month = date(current.year - (current.month == 1), 12 if current.month == 1 else current.month - 1, 1)
    if nxt.button("▶", key="next_month"):
        st.session_state.calendar_month = date(current.year + (current.month == 12), 1 if current.month == 12 else current.month + 1, 1)
    if reset.button("วันนี้", key="today_month"):
        st.session_state.calendar_month = today.replace(day=1)
    current = st.session_state.calendar_month
    center.markdown(f"### {MONTHS[current.month-1]} {current.year+543}")
    grouped = defaultdict(list)
    for subject, title, due, status in fetch_all("SELECT subject,title,due_date,status FROM homework WHERE substr(due_date,1,7)=? ORDER BY id", (current.isoformat()[:7],)):
        css = "planner-done" if status == "เสร็จแล้ว" else "planner-late" if due < today.isoformat() else ""
        grouped[due].append(f'<div class="planner-event {css}"><b>{escape(title)}</b><br>{escape(subject)} · {escape(status)}</div>')
    cells = []
    for week in calendar.Calendar(0).monthdatescalendar(current.year,current.month):
        for day in week:
            if day.month != current.month:
                cells.append('<div class="planner-cell planner-empty"></div>')
            else:
                css = "planner-today" if day == today else ""
                cells.append(f'<div class="planner-cell {css}"><b>{day.day}</b>{"".join(grouped[day.isoformat()])}</div>')
    render_grid(cells)
    st.caption("สีน้ำเงิน: งานค้าง • สีเขียว: เสร็จแล้ว • สีแดง: เลยกำหนด")

# ----------------------------
# เมนูด้านข้าง
# ----------------------------
with st.sidebar:
    st.markdown("# 📚 Study Planner")
    st.caption("ผู้ช่วยจัดการตารางเรียนและการบ้าน")
    st.divider()
    page = st.radio(
        "เมนูหลัก",
        ["🏠 ภาพรวม", "📅 ปฏิทิน", "🗓️ ตารางเรียน", "📝 การบ้าน"],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption("ข้อมูลถูกบันทึกไว้ในเครื่องของคุณ")
    st.caption("เวอร์ชัน 2.0")

# ----------------------------
# หน้า Dashboard
# ----------------------------
if page == "🏠 ภาพรวม":
    show_header("สวัสดี! 👋", "ยินดีต้อนรับสู่ Study Planner จัดการการเรียนของคุณได้ในที่เดียว")

    timetable_count = fetch_all("SELECT COUNT(*) FROM timetable")[0][0]
    homework_count = get_homework_counts()
    total_homework = sum(homework_count.values())

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📚 รายการเรียน", timetable_count)
    c2.metric("📝 การบ้านทั้งหมด", total_homework)
    c3.metric("⏳ งานที่ยังไม่เสร็จ", homework_count["ยังไม่เสร็จ"] + homework_count["กำลังทำ"])
    c4.metric("✅ งานที่เสร็จแล้ว", homework_count["เสร็จแล้ว"])

    st.write("")
    st.subheader("🗓️ ตารางเรียนประจำสัปดาห์")
    render_timetable()
    st.subheader("📅 ปฏิทินการบ้าน")
    render_calendar()
    st.subheader("⏰ งานที่ต้องติดตาม")
    upcoming = fetch_all("SELECT subject,title,due_date,status FROM homework WHERE status != 'เสร็จแล้ว' ORDER BY due_date LIMIT 7")
    if upcoming:
        for subject,title,due,status in upcoming:
            label = "เลยกำหนด" if due < date.today().isoformat() else "ครบกำหนดวันนี้" if due == date.today().isoformat() else "ส่ง " + format_date(due)
            st.write(f"**{title}** — {subject} | {label} | {status}")
    else:
        st.success("ไม่มีการบ้านค้าง")

    st.subheader("📊 สถานะการบ้าน")
    if total_homework:
        p1, p2, p3 = st.columns(3)
        p1.metric("ยังไม่เสร็จ", homework_count["ยังไม่เสร็จ"])
        p2.metric("กำลังทำ", homework_count["กำลังทำ"])
        p3.metric("เสร็จแล้ว", homework_count["เสร็จแล้ว"])
        st.progress(homework_count["เสร็จแล้ว"] / total_homework)
        st.caption(f"ทำเสร็จแล้ว {homework_count['เสร็จแล้ว']} จาก {total_homework} งาน")
    else:
        st.info("เมื่อเพิ่มการบ้านแล้ว ระบบจะแสดงสรุปความคืบหน้าที่นี่")

# ----------------------------
# หน้าจัดการตารางเรียน
# ----------------------------
elif page == "📅 ปฏิทิน":
    show_header("📅 ปฏิทินการบ้าน", "ดูงานตามวันกำหนดส่ง")
    render_calendar()

elif page == "🗓️ ตารางเรียน":
    show_header("🗓️ ตารางเรียน", "เพิ่มและจัดการรายวิชาที่เรียนในแต่ละวัน")

    render_timetable()
    tab_add, tab_manage = st.tabs(["➕ เพิ่มตารางเรียน", "🛠️ แก้ไข / ลบตารางเรียน"])

    with tab_add:
        with st.form("add_timetable_form", clear_on_submit=True):
            subject = st.text_input("ชื่อวิชา *", placeholder="เช่น คณิตศาสตร์")
            col1, col2 = st.columns(2)
            day = col1.selectbox("วันเรียน", DAYS)
            room = col2.text_input("ห้องเรียน", placeholder="เช่น ห้อง 301")
            col3, col4 = st.columns(2)
            start = col3.time_input("เวลาเริ่มเรียน", value=time(8, 30))
            end = col4.time_input("เวลาเลิกเรียน", value=time(10, 0))
            teacher = st.text_input("ชื่อผู้สอน (ไม่บังคับ)")
            submitted = st.form_submit_button("บันทึกตารางเรียน", use_container_width=True)

            if submitted:
                if not subject.strip():
                    st.error("กรุณากรอกชื่อวิชา")
                elif end <= start:
                    st.error("เวลาเลิกเรียนต้องอยู่หลังเวลาเริ่มเรียน")
                else:
                    execute_query(
                        """INSERT INTO timetable
                           (subject, day, start_time, end_time, room, teacher)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (subject.strip(), day, start.strftime("%H:%M"),
                         end.strftime("%H:%M"), room.strip(), teacher.strip()),
                    )
                    st.success("เพิ่มตารางเรียนเรียบร้อยแล้ว")
                    st.rerun()

    with tab_manage:
        rows = fetch_all(
            """SELECT id, subject, day, start_time, end_time, room, teacher
               FROM timetable ORDER BY day, start_time"""
        )
        if not rows:
            st.info("ยังไม่มีข้อมูลตารางเรียน")
        else:
            labels = {
                row[0]: f"{row[2]} | {row[3]}–{row[4]} | {row[1]}"
                for row in rows
            }
            selected_id = st.selectbox(
                "เลือกรายการที่ต้องการจัดการ",
                [row[0] for row in rows],
                format_func=lambda x: labels[x],
                key="selected_timetable",
            )
            selected = next(row for row in rows if row[0] == selected_id)

            with st.form(f"edit_timetable_form_{selected_id}"):
                new_subject = st.text_input("ชื่อวิชา", value=selected[1])
                col1, col2 = st.columns(2)
                new_day = col1.selectbox("วันเรียน", DAYS, index=DAYS.index(selected[2]))
                new_room = col2.text_input("ห้องเรียน", value=selected[5] or "")
                col3, col4 = st.columns(2)
                new_start = col3.time_input(
                    "เวลาเริ่มเรียน",
                    value=datetime.strptime(selected[3], "%H:%M").time(),
                )
                new_end = col4.time_input(
                    "เวลาเลิกเรียน",
                    value=datetime.strptime(selected[4], "%H:%M").time(),
                )
                new_teacher = st.text_input("ชื่อผู้สอน", value=selected[6] or "")
                update = st.form_submit_button("บันทึกการแก้ไข", use_container_width=True)

                if update:
                    if not new_subject.strip():
                        st.error("กรุณากรอกชื่อวิชา")
                    elif new_end <= new_start:
                        st.error("เวลาเลิกเรียนต้องอยู่หลังเวลาเริ่มเรียน")
                    else:
                        execute_query(
                            """UPDATE timetable
                               SET subject=?, day=?, start_time=?, end_time=?, room=?, teacher=?
                               WHERE id=?""",
                            (new_subject.strip(), new_day, new_start.strftime("%H:%M"),
                             new_end.strftime("%H:%M"), new_room.strip(),
                             new_teacher.strip(), selected_id),
                        )
                        st.success("แก้ไขข้อมูลเรียบร้อยแล้ว")
                        st.rerun()

            if st.button("🗑️ ลบรายการนี้", type="secondary", key="delete_timetable"):
                execute_query("DELETE FROM timetable WHERE id=?", (selected_id,))
                st.success("ลบรายการเรียบร้อยแล้ว")
                st.rerun()

    st.divider()
    st.subheader("รายการตารางเรียนทั้งหมด")
    all_rows = fetch_all(
        """SELECT subject, day, start_time, end_time, room, teacher
           FROM timetable
           ORDER BY CASE day
           WHEN 'วันจันทร์' THEN 1 WHEN 'วันอังคาร' THEN 2
           WHEN 'วันพุธ' THEN 3 WHEN 'วันพฤหัสบดี' THEN 4
           WHEN 'วันศุกร์' THEN 5 WHEN 'วันเสาร์' THEN 6 ELSE 7 END,
           start_time"""
    )
    if all_rows:
        st.dataframe(
            [
                {"วิชา": r[0], "วัน": r[1], "เริ่ม": r[2],
                 "เลิก": r[3], "ห้อง": r[4], "ผู้สอน": r[5]}
                for r in all_rows
            ],
            use_container_width=True,
            hide_index=True,
        )

# ----------------------------
# หน้าจัดการการบ้าน
# ----------------------------
elif page == "📝 การบ้าน":
    show_header("📝 จัดการการบ้าน", "บันทึกงานที่ได้รับมอบหมายและติดตามกำหนดส่ง")

    tab_add, tab_manage, tab_all = st.tabs(
        ["➕ เพิ่มการบ้าน", "🛠️ แก้ไข / ลบ / อัปเดตสถานะ", "📋 การบ้านทั้งหมด"]
    )

    with tab_add:
        with st.form("add_homework_form", clear_on_submit=True):
            subject = st.text_input("ชื่อวิชา *", placeholder="เช่น ภาษาอังกฤษ")
            title = st.text_input("ชื่อการบ้าน *", placeholder="เช่น แบบฝึกหัดบทที่ 2")
            due = st.date_input("วันกำหนดส่ง", value=date.today())
            description = st.text_area("รายละเอียดเพิ่มเติม (ไม่บังคับ)")
            submitted = st.form_submit_button("เพิ่มการบ้าน", use_container_width=True)

            if submitted:
                if not subject.strip() or not title.strip():
                    st.error("กรุณากรอกชื่อวิชาและชื่อการบ้าน")
                else:
                    execute_query(
                        """INSERT INTO homework
                           (subject, title, due_date, description, status)
                           VALUES (?, ?, ?, ?, ?)""",
                        (subject.strip(), title.strip(), due.isoformat(),
                         description.strip(), "ยังไม่เสร็จ"),
                    )
                    st.success("เพิ่มการบ้านเรียบร้อยแล้ว")
                    st.rerun()

    with tab_manage:
        rows = fetch_all(
            """SELECT id, subject, title, due_date, description, status
               FROM homework ORDER BY due_date ASC"""
        )
        if not rows:
            st.info("ยังไม่มีรายการการบ้าน")
        else:
            labels = {
                row[0]: f"{row[2]} | {row[1]} | ส่ง {format_date(row[3])}"
                for row in rows
            }
            selected_id = st.selectbox(
                "เลือกรายการการบ้าน",
                [row[0] for row in rows],
                format_func=lambda x: labels[x],
                key="selected_homework",
            )
            selected = next(row for row in rows if row[0] == selected_id)

            with st.form(f"edit_homework_form_{selected_id}"):
                new_subject = st.text_input("ชื่อวิชา", value=selected[1])
                new_title = st.text_input("ชื่อการบ้าน", value=selected[2])
                new_due = st.date_input(
                    "วันกำหนดส่ง",
                    value=datetime.strptime(selected[3], "%Y-%m-%d").date(),
                )
                new_description = st.text_area(
                    "รายละเอียด", value=selected[4] or ""
                )
                new_status = st.selectbox(
                    "สถานะ", STATUSES, index=STATUSES.index(selected[5])
                )
                update = st.form_submit_button("บันทึกการแก้ไข", use_container_width=True)

                if update:
                    if not new_subject.strip() or not new_title.strip():
                        st.error("กรุณากรอกชื่อวิชาและชื่อการบ้าน")
                    else:
                        execute_query(
                            """UPDATE homework
                               SET subject=?, title=?, due_date=?, description=?, status=?
                               WHERE id=?""",
                            (new_subject.strip(), new_title.strip(),
                             new_due.isoformat(), new_description.strip(),
                             new_status, selected_id),
                        )
                        st.success("อัปเดตการบ้านเรียบร้อยแล้ว")
                        st.rerun()

            if st.button("🗑️ ลบการบ้านรายการนี้", key="delete_homework"):
                execute_query("DELETE FROM homework WHERE id=?", (selected_id,))
                st.success("ลบการบ้านเรียบร้อยแล้ว")
                st.rerun()

    with tab_all:
        all_homework = fetch_all(
            """SELECT subject, title, due_date, status, description
               FROM homework ORDER BY due_date ASC"""
        )
        if all_homework:
            filter_status = st.selectbox(
                "กรองตามสถานะ",
                ["ทั้งหมด"] + STATUSES,
                key="homework_filter",
            )
            filtered = [
                r for r in all_homework
                if filter_status == "ทั้งหมด" or r[3] == filter_status
            ]
            st.dataframe(
                [
                    {"วิชา": r[0], "การบ้าน": r[1],
                     "กำหนดส่ง": format_date(r[2]), "สถานะ": r[3],
                     "รายละเอียด": r[4]}
                    for r in filtered
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("ยังไม่มีรายการการบ้าน เพิ่มรายการแรกได้ที่แท็บ “เพิ่มการบ้าน”")

st.sidebar.markdown("---")
st.sidebar.caption("Study Planner • พัฒนาเพื่อการเรียนรู้")
