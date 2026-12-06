import re
from pathlib import Path
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="Data Center AI Maintenance", page_icon="🔧", layout="wide")
st.title("🔧 Data Center AI Maintenance Assistant")
st.caption("Schneider Electric BD3 knowledge base · Search + optional local Ollama explanation")
DEFAULT_FILE = "Schneider_BD3_Maintenance_Knowledge_Base.xlsx"

with st.sidebar:
    st.header("Knowledge Base")
    uploaded = st.file_uploader("Upload maintenance Excel (.xlsx)", type=["xlsx"])
    st.write("Or put the Excel next to app.py to load it automatically.")
    model = st.text_input("Ollama model", value="qwen2.5:3b")
    use_ai = st.checkbox("Generate AI explanation using Ollama", value=True)

try:
    if uploaded is not None:
        df = pd.read_excel(uploaded, sheet_name="Maintenance KB")
    elif Path(DEFAULT_FILE).exists():
        df = pd.read_excel(DEFAULT_FILE, sheet_name="Maintenance KB")
    else:
        st.info(f"Please upload your Excel file or save {DEFAULT_FILE} in this folder.")
        st.stop()
except Exception as e:
    st.error(f"Could not read the Excel: {e}")
    st.stop()

columns = ["ID", "Category", "Equipment", "Fault / Trigger", "Checks / Evidence",
           "Documented action / guidance", "Source type", "Frequency",
           "Safety / authorization", "PDF page", "Source document", "Notes"]
missing = [c for c in columns if c not in df.columns]
if missing:
    st.error(f"Missing required columns: {', '.join(missing)}")
    st.stop()
df = df.fillna("")
st.success(f"Loaded {len(df)} maintenance knowledge records")
query = st.text_input("Enter alarm, equipment, or symptom", placeholder="e.g. UPS battery flashing red / cooling / fire alarm")

if query.strip():
    tokens = [x.lower() for x in re.findall(r"[A-Za-z0-9]+", query) if len(x) > 1]
    weights = {"Fault / Trigger": 4, "Equipment": 3, "Category": 3,
               "Checks / Evidence": 2, "Documented action / guidance": 1}
    def rank(row):
        score = 0
        for col, weight in weights.items():
            content = str(row[col]).lower()
            score += sum(weight for tok in tokens if tok in content)
        return score
    matches = df.copy()
    matches["_score"] = df.apply(rank, axis=1)
    matches = matches[matches["_score"] > 0].sort_values("_score", ascending=False).head(6)
    if matches.empty:
        st.warning("No matching records found in the Excel. Try a shorter equipment name or alarm phrase.")
    else:
        st.subheader("📚 Matches from manufacturer-based Excel")
        for _, row in matches.iterrows():
            with st.expander(f"{row['ID']} · {row['Equipment']} · {row['Fault / Trigger']} · PDF p. {row['PDF page']}", expanded=False):
                st.write("**Checks / Evidence:**", row["Checks / Evidence"])
                st.write("**Documented guidance:**", row["Documented action / guidance"])
                st.write("**Safety / authorization:**", row["Safety / authorization"])
                st.write("**Source:**", row["Source document"], "— PDF page", row["PDF page"])
        if use_ai and st.button("🤖 Explain using Ollama", type="primary"):
            context = "\n\n".join(
                f"Record {r['ID']}; equipment: {r['Equipment']}; symptom: {r['Fault / Trigger']}; "
                f"checks: {r['Checks / Evidence']}; guidance: {r['Documented action / guidance']}; "
                f"authorization: {r['Safety / authorization']}; PDF page: {r['PDF page']}"
                for _, r in matches.iterrows()
            )
            prompt = (
                "You assist a data-center junior operations technician. Use ONLY the reference records below. "
                "Do not invent causes, repair steps, thresholds, or page numbers. "
                "Clearly distinguish recorded observations from possible causes. "
                "Never instruct unqualified users to open live electrical equipment, switch UPS bypass, "
                "disable fire protection, or perform hazardous repairs. Recommend logging and escalating as needed. "
                "If the source cannot answer, say so. Give a concise answer with citations of record ID and PDF page. "
                f"\nUSER QUESTION: {query}\n\nREFERENCE RECORDS:\n{context}"
            )
            try:
                with st.spinner("Asking local Ollama…"):
                    r = requests.post("http://127.0.0.1:11434/api/generate",
                        json={"model": model, "prompt": prompt, "stream": False}, timeout=180)
                    r.raise_for_status()
                    answer = r.json().get("response", "No response from model.")
                st.subheader("AI explanation")
                st.write(answer)
            except requests.RequestException as e:
                st.error(f"Ollama connection failed: {e}. Check that Ollama is running and the model name is correct.")
else:
    st.info("Try: **Battery LED flashing red** or **Cooling**")

st.divider()
st.caption("Educational and operator-support prototype. Confirm all actions against current manufacturer manuals and site procedures. Electrical and other hazardous maintenance requires authorized qualified personnel.")
