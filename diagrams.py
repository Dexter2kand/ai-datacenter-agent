import streamlit as st


def electrical_diagram():

    st.subheader("⚡ Electrical Infrastructure")

    st.graphviz_chart("""
        digraph Electrical {

            graph [
                bgcolor="#0F172A",
                rankdir=TB,
                pad=0.4,
                nodesep=0.5,
                ranksep=0.6
            ];

            node [
                shape=box,
                style="rounded,filled",
                fillcolor="#1E293B",
                color="#38BDF8",
                fontcolor="white",
                fontname="Arial",
                fontsize=13,
                margin=0.2
            ];

            edge [
                color="#22C55E",
                penwidth=2
            ];

            Utility [label="Utility Power\\n400 V / 50 Hz"];
            Generator [label="Diesel Generator"];
            ATS [label="Automatic Transfer Switch"];
            UPS [label="UPS System"];
            Battery [label="Battery Bank"];
            PDU_A [label="PDU - A"];
            PDU_B [label="PDU - B"];
            Rack [label="IT Server Racks"];

            {rank=same; Utility; Generator;}
            {rank=same; UPS; Battery;}
            {rank=same; PDU_A; PDU_B;}

            Utility -> ATS;
            Generator -> ATS [
                style=dashed,
                color="#F59E0B"
            ];

            ATS -> UPS;

            Battery -> UPS [
                dir=both,
                color="#38BDF8"
            ];

            UPS -> PDU_A;
            UPS -> PDU_B;

            PDU_A -> Rack;
            PDU_B -> Rack;
        }
    """)


def cooling_diagram():

    st.subheader("❄️ Cooling Infrastructure")

    st.graphviz_chart("""
        digraph Cooling {

            graph [
                bgcolor="#0F172A",
                rankdir=LR,
                pad=0.4,
                nodesep=0.5
            ];

            node [
                shape=box,
                style="rounded,filled",
                fillcolor="#1E293B",
                color="#38BDF8",
                fontcolor="white",
                fontname="Arial",
                fontsize=13,
                margin=0.2
            ];

            edge [
                color="#38BDF8",
                fontcolor="white",
                penwidth=2,
                fontsize=10
            ];

            Chiller [label="Chiller"];
            Pump [label="Water Pump"];
            CRAH [label="CRAH Unit"];
            Rack [label="Server Room"];

            Chiller -> Pump;
            Pump -> CRAH [label="Cold Water"];
            CRAH -> Chiller [
                label="Return Water",
                color="#F59E0B"
            ];

            CRAH -> Rack [label="Cold Air"];
            Rack -> CRAH [
                label="Hot Air",
                color="#F59E0B"
            ];
        }
    """)