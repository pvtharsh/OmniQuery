import importlib
import os
import tempfile

import pandas as pd
import streamlit as st

import universal_pipeline as up
from db_loader import load_files

importlib.reload(up)  # hamesha latest universal_pipeline.py load ho
Engine = up.Engine
ValidationError = up.ValidationError
VERSION = getattr(up, "VERSION", "VERSION line nahi mili")

DB_PATH = "app_data.db"

st.set_page_config(page_title="QueryMind AI", layout="wide")
st.title("QueryMind AI")
st.caption("CSV ya Excel upload karo aur Hinglish mein sawal poochho")

# ---------- 1. Data upload ----------
uploaded = st.file_uploader(
    "Apni CSV / Excel file(s) daalo", type=["csv", "xlsx"], accept_multiple_files=True
)

if not uploaded:
    st.info("Pehle koi file upload karo.")
    st.stop()

sig = [(f.name, f.size) for f in uploaded]
if st.session_state.get("sig") != sig:
    tmp = tempfile.mkdtemp()
    paths = []
    for f in uploaded:
        p = os.path.join(tmp, f.name)
        with open(p, "wb") as out:
            out.write(f.getbuffer())
        paths.append(p)
    st.session_state.summary = load_files(paths, DB_PATH)
    st.session_state.sig = sig
    for k in ("result", "pending", "engine_key"):
        st.session_state.pop(k, None)

with st.expander("Upload hui tables", expanded=False):
    for table, cols, n in st.session_state.summary:
        st.write(f"**{table}** ({n} rows): {', '.join(cols)}")

# ---------- 2. Sensitive tables ----------
all_tables = [t for t, _, _ in st.session_state.summary]
blocked = st.multiselect("Sensitive tables (inhe kabhi access nahi milega)", all_tables)

key = (
    tuple(st.session_state.sig),
    tuple(blocked),
    os.path.getmtime("universal_pipeline.py"),
)
if st.session_state.get("engine_key") != key:
    st.session_state.engine = Engine(DB_PATH, blocked)
    st.session_state.engine_key = key
    st.session_state.pop("result", None)
    st.session_state.pop("pending", None)
eng = st.session_state.engine
st.caption(f"Code version: {VERSION} | Engine tables: {eng.tables}")


def run_query(q):
    try:
        tables = eng.retrieve(q)
        res = eng.answer(q, eng.schema(tables))
        st.session_state.result = {"question": q, "tables": tables, "res": res, "error": None}
    except ValidationError as e:
        st.session_state.result = {
            "question": q,
            "error": f"BLOCKED by validator: {e}",
            "attempts": getattr(e, "attempts", []),
        }
    except Exception as e:
        st.session_state.result = {
            "question": q,
            "error": f"Error: {e}",
            "attempts": getattr(e, "attempts", []),
        }


# ---------- 3. Sawal ----------
question = st.text_input("Sawal poochho (Hindi/English/Hinglish)")
use_planner = st.checkbox(
    "Planner use karo (unclear sawal par wapas poochhe)", value=False
)

if st.button("Poochho", type="primary") and question.strip():
    st.session_state.pop("result", None)
    st.session_state.pending = None
    if use_planner:
        with st.spinner("Soch raha hoon..."):
            p = eng.plan(question.strip())
    else:
        p = {"clear": True, "clarifying_question": "", "options": []}

    if p["clear"] or not p["options"]:
        with st.spinner("Jawab dhundh raha hoon..."):
            run_query(question.strip())
    else:
        st.session_state.pending = {"q": question.strip(), "plan": p}

# Planner ne kuch poochha hai
pending = st.session_state.get("pending")
if pending:
    st.warning(pending["plan"]["clarifying_question"])
    choice = st.radio("Apna matlab chuno:", pending["plan"]["options"], key="clarify")
    if st.button("Aage badho"):
        q = f"{pending['q']} (Clarification: {choice})"
        st.session_state.pending = None
        with st.spinner("Jawab dhundh raha hoon..."):
            run_query(q)
        st.rerun()

# ---------- 4. Jawab ----------
r = st.session_state.get("result")
if r:
    st.subheader("Jawab")
    if r["error"]:
        st.error(r["error"])
        if r.get("attempts"):
            with st.expander("Kya SQL try hui?", expanded=True):
                for i, a in enumerate(r["attempts"], 1):
                    st.write(f"Attempt {i}: {a['error']}")
                    st.code(a["sql"], language="sql")
    else:
        res = r["res"]
        df = pd.DataFrame(res["rows"], columns=res["columns"])
        if df.empty:
            st.write("Koi row nahi mili.")
        else:
            st.dataframe(df, use_container_width=True)
        st.caption(f"{len(df)} rows")
        with st.expander("SQL aur tables dekho"):
            st.write("Chuni gayi tables:", r["tables"])
            for i, a in enumerate(res["attempts"], 1):
                st.write(f"Attempt {i}: {'OK' if a['error'] is None else 'ERROR: ' + a['error']}")
                st.code(a["sql"], language="sql")