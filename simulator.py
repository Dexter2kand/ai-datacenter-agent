
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

BASE_DIR = Path(__file__).resolve().parent

SIMULATORS = {
    "⚡ Power Distribution": "power_simulator.html",
    "🔌 UPS Internal System": "ups_simulator.html",
    "🔋 Battery Pack": "battery_simulator.html",
    "⚙️ Diesel Generator": "generator_simulator.html",
    "❄️ Cooling System": "cooling_simulator.html",
    "🧊 Chiller Internal System": "chiller_simulator.html",
    "🏢 3D Data Center": "datacenter_3d.html",
    "🏢 3D Data Center": "datacenter_3d.html",
}


def show_simulator():

    st.header("Virtual Data Center Lab")

    st.caption(
        "Interactive Infrastructure Simulation & Fault Injection"
    )

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Simulation Modules", len(SIMULATORS))

    with col2:
        st.metric("Simulation Mode", "Interactive")

    selected = st.selectbox(
        "Select Infrastructure System",
        list(SIMULATORS.keys())
    )

    st.divider()

    html_path = BASE_DIR / SIMULATORS[selected]

    if not html_path.exists():
        st.error(f"Simulation file not found: {html_path.name}")
        return

    html_code = html_path.read_text(encoding="utf-8")

    components.html(
        html_code,
        height=1200,
        scrolling=True
    )
