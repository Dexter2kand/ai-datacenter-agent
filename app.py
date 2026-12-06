
import hashlib
from translations import tr, language_selector
from pathlib import Path
from ticket_manager import show_ticket_manager
import streamlit as st
import pandas as pd
from diagrams import electrical_diagram, cooling_diagram
from ai_agent import analyze_incident
from simulator import show_simulator
from database import (
    init_database,
    init_technical_knowledge,
    get_connection,
    add_equipment,
    get_equipment,
    add_incident,
    get_incidents
)
from rag import index_pdf, ask_rag


# ----------------------------------
# APPLICATION CONFIGURATION
# ----------------------------------

st.set_page_config(
    page_title="AI Data Center Agent",
    page_icon="🏢",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
MANUALS_DIR = BASE_DIR / "manuals"
MANUALS_DIR.mkdir(exist_ok=True)

init_database()
init_technical_knowledge()

st.title("🏢 AI Data Center Troubleshooting")
st.caption(
    "Equipment, Incident & AI Knowledge Management"
)


# ----------------------------------
# NAVIGATION
# ----------------------------------
language_selector()

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Infrastructure Simulator",
        "Equipment Registry",
        "Ticket Management",
        "Technical Knowledge Base",
        "AI Troubleshooting",
        "RAG Knowledge Assistant"
    ],
    format_func=tr,
    key="navigation_page"
)

equipment = get_equipment()
incidents = get_incidents()


# ----------------------------------
# DASHBOARD
# ----------------------------------

if page == "Dashboard":

    st.header("📊 Data Center Dashboard")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Equipment", len(equipment))
    col2.metric("Total Incidents", len(incidents))

    verified = sum(
        1 for i in incidents
        if i["verification_status"] == "Verified"
    )

    col3.metric("Verified Repairs", verified)

    st.divider()

    st.header("Infrastructure Overview")

    st.caption("Conceptual data center infrastructure")

    power_tab, cooling_tab = st.tabs([
        "⚡ Electrical System",
        "❄️ Cooling System"
    ])

    with power_tab:
        electrical_diagram()

    with cooling_tab:
        cooling_diagram()

    st.divider()

    if equipment:
        df = pd.DataFrame(equipment)

        st.subheader("Equipment by Category")
        st.bar_chart(df["category"].value_counts())

    if incidents:
        st.subheader("Recent Incidents")
        st.dataframe(
            pd.DataFrame(incidents),
            width="stretch"
        )


# ----------------------------------
# EQUIPMENT REGISTRY
# ----------------------------------

elif page == "Infrastructure Simulator":
    show_simulator()
elif page == "Equipment Registry":

    st.header("⚙️ Equipment Registry")

    with st.form("equipment_form"):

        name = st.text_input("Equipment Name")

        category = st.selectbox(
            "Category",
            [
                "UPS",
                "Battery",
                "PDU",
                "Generator",
                "CRAC",
                "CRAH",
                "Chiller",
                "Server",
                "Network",
                "BMS",
                "Other"
            ]
        )

        manufacturer = st.text_input("Manufacturer")
        model = st.text_input("Model")
        location = st.text_input("Location")

        submitted = st.form_submit_button(
            "Add Equipment"
        )

        if submitted:

            if not name.strip():
                st.error("Equipment name is required.")

            else:
                add_equipment(
                    name,
                    category,
                    manufacturer,
                    model,
                    location
                )

                st.success(
                    "Equipment added successfully!"
                )
                st.rerun()

    st.subheader("Registered Equipment")

    if equipment:
        st.dataframe(
            pd.DataFrame(equipment),
            width="stretch"
        )
    else:
        st.info("No equipment registered yet.")


# ----------------------------------
# INCIDENT MANAGEMENT
# ----------------------------------
elif page == "Ticket Management":
    show_ticket_manager()

# ----------------------------------
# TECHNICAL KNOWLEDGE BASE
# ----------------------------------

elif page == "Technical Knowledge Base":

    st.header("📘 Technical Knowledge Base")

    st.caption(
        "Engineering knowledge, operating principles "
        "and equipment troubleshooting"
    )

    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM technical_knowledge
            ORDER BY category, title
        """).fetchall()

        knowledge = [dict(row) for row in rows]

    if not knowledge:

        st.info("No technical knowledge available.")

    else:

        categories = sorted({
            item["category"]
            for item in knowledge
        })

        selected_category = st.selectbox(
            "Equipment Category",
            categories
        )

        filtered = [
            item for item in knowledge
            if item["category"] == selected_category
        ]

        col1, col2 = st.columns(2)

        col1.metric(
            "Equipment Categories",
            len(categories)
        )

        col2.metric(
            "Technical Articles",
            len(filtered)
        )

        st.divider()

        for item in filtered:

            st.subheader(item["title"])

            st.caption(
                f"Component: {item['component']}"
            )

            tabs = st.tabs([
                "Working Principle",
                "Parameters",
                "Common Faults",
                "Troubleshooting",
                "Maintenance",
                "Safety"
            ])

            fields = [
                "working_principle",
                "technical_parameters",
                "common_faults",
                "troubleshooting",
                "preventive_maintenance",
                "safety_requirements"
            ]

            for tab, field in zip(tabs, fields):

                with tab:
                    st.write(
                        item[field]
                        or "No information available."
                    )

            st.caption(
                f"Source: {item['source'] or 'Not specified'}"
            )

            st.divider()

# ----------------------------------
# AI TROUBLESHOOTING
# ----------------------------------

elif page == "AI Troubleshooting":

    st.header("🤖 AI Troubleshooting Assistant")

    question = st.text_area(
        "Describe the equipment fault",
        placeholder=(
            "UPS-02 reports FAN_FAILURE "
            "and high temperature"
        )
    )

    if st.button("Analyze Incident"):

        if not question.strip():
            st.warning(
                "Please describe the incident."
            )

        else:

            with st.spinner("AI is analyzing..."):

                try:
                    answer = analyze_incident(question)
                    st.markdown(answer)

                except Exception as error:
                    st.error(
                        f"Analysis failed: {error}"
                    )


# ----------------------------------
# RAG KNOWLEDGE ASSISTANT
# ----------------------------------

elif page == "RAG Knowledge Assistant":

    st.header("📚 RAG Knowledge Assistant")

    st.caption(
        "AI-powered technical manual search "
        "and troubleshooting"
    )

    st.subheader("📄 Upload Technical Manual")

    uploaded_file = st.file_uploader(
        "Upload a PDF equipment manual",
        type=["pdf"]
    )

    if uploaded_file is not None:

        st.info(
            f"Selected document: {uploaded_file.name}"
        )

        if st.button("Index PDF"):

            with st.spinner(
                "Reading and indexing PDF..."
            ):

                try:
                    file_bytes = uploaded_file.getvalue()

                    file_hash = hashlib.sha256(
                        file_bytes
                    ).hexdigest()

                    pdf_path = (
                        MANUALS_DIR / f"{file_hash}.pdf"
                    )

                    pdf_path.write_bytes(file_bytes)

                    result = index_pdf(pdf_path)

                    st.success(result)

                except Exception as error:
                    st.error(
                        f"PDF indexing failed: {error}"
                    )

    st.divider()

    st.subheader("🧠 Ask Your Technical Manual")

    question = st.text_area(
        "Enter your technical question",
        placeholder=(
            "What are the UPS battery requirements?"
        ),
        height=120
    )

    if st.button(
        "Ask AI",
        type="primary"
    ):

        if not question.strip():

            st.warning(
                "Please enter a technical question."
            )

        else:

            with st.spinner(
                "Searching manuals and generating answer..."
            ):

                try:
                    answer = ask_rag(question)

                    st.subheader("🤖 AI Answer")
                    st.markdown(answer)

                except Exception as error:
                    st.error(
                        f"RAG analysis failed: {error}"
                    )

    st.divider()

    st.caption(
        "Powered by Ollama, LangChain, "
        "ChromaDB and Streamlit | Local AI"
    )
