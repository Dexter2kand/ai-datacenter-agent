
import streamlit as st
import pandas as pd

from database import get_connection, get_equipment, init_database


STATUSES = [
    "Open",
    "In Progress",
    "Resolved",
    "Verified",
    "Closed"
]

PRIORITIES = [
    "Low",
    "Medium",
    "High",
    "Critical"
]

TICKET_TYPES = [
    "Incident",
    "Service Request",
    "Maintenance",
    "Change Request",
    "Problem"
]


# ==========================================
# DATABASE
# ==========================================

def init_ticket_system():

    init_database()

    with get_connection() as conn:

        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(incidents)"
            ).fetchall()
        }

        new_columns = {
            "title": "TEXT",
            "ticket_type": "TEXT DEFAULT 'Incident'",
            "status": "TEXT DEFAULT 'Open'",
            "priority": "TEXT DEFAULT 'Medium'",
            "assigned_to": "TEXT",
            "sla_hours": "INTEGER DEFAULT 24",
            "updated_at": "TEXT",
            "resolved_at": "TEXT",
            "closed_at": "TEXT"
        }

        for name, definition in new_columns.items():

            if name not in columns:

                conn.execute(
                    f"ALTER TABLE incidents "
                    f"ADD COLUMN {name} {definition}"
                )

                if name == "status":
                    conn.execute("""
                        UPDATE incidents
                        SET status = 'Verified'
                        WHERE verification_status = 'Verified'
                    """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS ticket_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                technician TEXT,
                notes TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(ticket_id)
                    REFERENCES incidents(id)
            )
        """)


def get_tickets():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT
                incidents.*,
                printf('INC-%05d', incidents.id)
                    AS ticket_number,
                equipment.name AS equipment_name,
                equipment.category AS category,
                equipment.location AS location
            FROM incidents
            JOIN equipment
                ON incidents.equipment_id = equipment.id
            ORDER BY incidents.id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def create_ticket(
    equipment_id,
    title,
    ticket_type,
    priority,
    alarm_code,
    symptoms,
    assigned_to,
    sla_hours
):

    with get_connection() as conn:

        cursor = conn.execute("""
            INSERT INTO incidents (
                equipment_id,
                title,
                ticket_type,
                priority,
                alarm_code,
                symptoms,
                assigned_to,
                sla_hours,
                status,
                updated_at
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?,
                'Open', CURRENT_TIMESTAMP
            )
        """, (
            equipment_id,
            title,
            ticket_type,
            priority,
            alarm_code,
            symptoms,
            assigned_to,
            sla_hours
        ))

        ticket_id = cursor.lastrowid

        conn.execute("""
            INSERT INTO ticket_history (
                ticket_id,
                action,
                technician,
                notes
            )
            VALUES (?, ?, ?, ?)
        """, (
            ticket_id,
            "Ticket Created",
            assigned_to,
            symptoms
        ))

        return ticket_id


def update_ticket(
    ticket_id,
    status,
    priority,
    assigned_to,
    root_cause,
    corrective_action,
    technician,
    notes
):

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        old = conn.execute("""
            SELECT status
            FROM incidents
            WHERE id = ?
        """, (ticket_id,)).fetchone()

        if old is None:
            raise ValueError("Ticket not found")

        old_status = old["status"]

        conn.execute("""
            UPDATE incidents
            SET status = ?,
                priority = ?,
                assigned_to = ?,
                root_cause = ?,
                corrective_action = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (
            status,
            priority,
            assigned_to,
            root_cause,
            corrective_action,
            ticket_id
        ))

        if status in ("Open", "In Progress"):

            conn.execute("""
                UPDATE incidents
                SET resolved_at = NULL,
                    closed_at = NULL,
                    verification_status = 'Unverified'
                WHERE id = ?
            """, (ticket_id,))

        elif status in ("Resolved", "Verified", "Closed"):

            conn.execute("""
                UPDATE incidents
                SET resolved_at = COALESCE(
                    resolved_at, CURRENT_TIMESTAMP
                )
                WHERE id = ?
            """, (ticket_id,))

            verification = (
                "Verified"
                if status in ("Verified", "Closed")
                else "Unverified"
            )

            conn.execute("""
                UPDATE incidents
                SET verification_status = ?
                WHERE id = ?
            """, (verification, ticket_id))

            if status == "Closed":
                conn.execute("""
                    UPDATE incidents
                    SET closed_at = COALESCE(
                        closed_at, CURRENT_TIMESTAMP
                    )
                    WHERE id = ?
                """, (ticket_id,))
            else:
                conn.execute("""
                    UPDATE incidents
                    SET closed_at = NULL
                    WHERE id = ?
                """, (ticket_id,))

        conn.execute("""
            INSERT INTO ticket_history (
                ticket_id,
                action,
                technician,
                notes
            )
            VALUES (?, ?, ?, ?)
        """, (
            ticket_id,
            f"Update: {old_status} -> {status}",
            technician,
            notes
        ))


def get_ticket_history(ticket_id):

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT *
            FROM ticket_history
            WHERE ticket_id = ?
            ORDER BY id DESC
        """, (ticket_id,)).fetchall()

        return [dict(row) for row in rows]


# ==========================================
# USER INTERFACE
# ==========================================

def show_ticket_manager():

    init_ticket_system()

    st.header("🎫 Ticket Management System")

    st.caption(
        "Incident Management | Maintenance | Service Requests"
    )

    tickets = get_tickets()

    open_count = sum(
        t["status"] == "Open" for t in tickets
    )

    progress_count = sum(
        t["status"] == "In Progress" for t in tickets
    )

    resolved_count = sum(
        t["status"] in ("Resolved", "Verified", "Closed")
        for t in tickets
    )

    critical_count = sum(
        t["priority"] == "Critical"
        and t["status"] in ("Open", "In Progress")
        for t in tickets
    )

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric("Total Tickets", len(tickets))
    c2.metric("Open", open_count)
    c3.metric("In Progress", progress_count)
    c4.metric("Resolved / Closed", resolved_count)
    c5.metric("Active Critical", critical_count)

    st.divider()

    tab1, tab2, tab3 = st.tabs([
        "📋 Ticket Overview",
        "➕ Create Ticket",
        "🔧 Manage Ticket"
    ])

    # ======================================
    # TICKET OVERVIEW
    # ======================================

    with tab1:

        st.subheader("Ticket Overview")

        col1, col2, col3 = st.columns(3)

        with col1:
            status_filter = st.selectbox(
                "Status",
                ["All"] + STATUSES
            )

        with col2:
            priority_filter = st.selectbox(
                "Priority",
                ["All"] + PRIORITIES
            )

        with col3:
            search = st.text_input("Search Tickets")

        filtered = []

        for ticket in tickets:

            if (
                status_filter != "All"
                and ticket["status"] != status_filter
            ):
                continue

            if (
                priority_filter != "All"
                and ticket["priority"] != priority_filter
            ):
                continue

            if search and search.lower() not in str(ticket).lower():
                continue

            filtered.append(ticket)

        if filtered:

            df = pd.DataFrame(filtered)

            df["title"] = df["title"].fillna(
                df["alarm_code"]
            )

            columns = [
                "ticket_number",
                "equipment_name",
                "title",
                "ticket_type",
                "priority",
                "status",
                "assigned_to",
                "created_at"
            ]

            def status_color(value):

                colors = {
                    "Open": "#f87171",
                    "In Progress": "#fbbf24",
                    "Resolved": "#4ade80",
                    "Verified": "#22d3ee",
                    "Closed": "#94a3b8",
                    "Critical": "#f87171",
                    "High": "#fb923c",
                    "Medium": "#fbbf24",
                    "Low": "#4ade80"
                }

                return (
                    f"color: {colors.get(value, '#ffffff')};"
                    "font-weight: bold;"
                )

            styled = df[columns].style.map(
                status_color,
                subset=["status", "priority"]
            )

            st.dataframe(
                styled,
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "Export Tickets CSV",
                df[columns].to_csv(index=False),
                file_name="datacenter_tickets.csv",
                mime="text/csv"
            )

        else:

            st.info("No matching tickets.")

    # ======================================
    # CREATE TICKET
    # ======================================

    with tab2:

        st.subheader("Create New Ticket")

        equipment = get_equipment()

        if not equipment:

            st.warning("Register equipment first.")

        else:

            equipment_map = {
                f"{e['name']} — ID {e['id']}": e["id"]
                for e in equipment
            }

            with st.form("create_ticket_form"):

                title = st.text_input("Ticket Title")

                col1, col2 = st.columns(2)

                with col1:

                    selected_equipment = st.selectbox(
                        "Equipment",
                        list(equipment_map.keys())
                    )

                    ticket_type = st.selectbox(
                        "Ticket Type",
                        TICKET_TYPES
                    )

                    priority = st.selectbox(
                        "Priority",
                        PRIORITIES,
                        index=1
                    )

                with col2:

                    alarm_code = st.text_input("Alarm Code")

                    assigned_to = st.text_input("Assigned To")

                    sla_hours = st.number_input(
                        "SLA Hours",
                        min_value=1,
                        max_value=720,
                        value=24
                    )

                symptoms = st.text_area(
                    "Problem Description / Symptoms"
                )

                submitted = st.form_submit_button(
                    "Create Ticket"
                )

                if submitted:

                    if not title.strip() or not symptoms.strip():

                        st.error(
                            "Title and description are required."
                        )

                    else:

                        ticket_id = create_ticket(
                            equipment_map[selected_equipment],
                            title,
                            ticket_type,
                            priority,
                            alarm_code,
                            symptoms,
                            assigned_to,
                            sla_hours
                        )

                        st.session_state["ticket_message"] = (
                            f"INC-{ticket_id:05d} created successfully."
                        )

                        st.rerun()

        if "ticket_message" in st.session_state:
            st.success(
                st.session_state.pop("ticket_message")
            )

    # ======================================
    # MANAGE TICKET
    # ======================================

    with tab3:

        st.subheader("Manage Existing Ticket")

        if not tickets:

            st.info("No tickets available.")

        else:

            ticket_map = {
                f"{t['ticket_number']} | "
                f"{t['equipment_name']} | "
                f"{t['title'] or t['alarm_code'] or 'Incident'}":
                t for t in tickets
            }

            selected = st.selectbox(
                "Select Ticket",
                list(ticket_map.keys())
            )

            ticket = ticket_map[selected]

            st.markdown(
                f"### {ticket['ticket_number']}"
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Equipment",
                ticket["equipment_name"]
            )

            c2.metric(
                "Current Status",
                ticket["status"]
            )

            c3.metric(
                "Priority",
                ticket["priority"]
            )

            st.write(
                "**Location:**",
                ticket["location"]
            )

            st.write(
                "**Symptoms:**",
                ticket["symptoms"]
            )

            st.write(
                "**Created:**",
                ticket["created_at"]
            )

            st.write(
                "**Resolved:**",
                ticket["resolved_at"] or "Not recorded"
            )

            st.write(
                "**Closed:**",
                ticket["closed_at"] or "Not recorded"
            )

            with st.form(f"update_ticket_{ticket['id']}"):

                col1, col2 = st.columns(2)

                with col1:

                    status = st.selectbox(
                        "Update Status",
                        STATUSES,
                        index=STATUSES.index(ticket["status"])
                    )

                    priority = st.selectbox(
                        "Update Priority",
                        PRIORITIES,
                        index=PRIORITIES.index(
                            ticket["priority"]
                        )
                    )

                with col2:

                    assigned_to = st.text_input(
                        "Assigned To",
                        value=ticket["assigned_to"] or ""
                    )

                    technician = st.text_input(
                        "Technician Name"
                    )

                root_cause = st.text_area(
                    "Root Cause",
                    value=ticket["root_cause"] or ""
                )

                corrective_action = st.text_area(
                    "Corrective Action",
                    value=ticket["corrective_action"] or ""
                )

                notes = st.text_area("Activity Notes")

                submitted = st.form_submit_button(
                    "Save Ticket Update"
                )

                if submitted:

                    if not technician.strip():
                        st.error("Enter technician name.")

                    elif (
                        status in ("Resolved", "Verified", "Closed")
                        and not corrective_action.strip()
                    ):
                        st.error("Enter corrective action first.")

                    else:

                        update_ticket(
                            ticket["id"],
                            status,
                            priority,
                            assigned_to,
                            root_cause,
                            corrective_action,
                            technician,
                            notes
                        )

                        st.rerun()

            st.divider()

            st.subheader("Activity Timeline")

            history = get_ticket_history(
                ticket["id"]
            )

            if history:

                for event in history:

                    with st.container(border=True):

                        st.markdown(
                            f"**{event['action']}**"
                        )

                        st.caption(
                            event["created_at"]
                        )

                        st.write(
                            "Technician:",
                            event["technician"] or "-"
                        )

                        if event["notes"]:
                            st.write(event["notes"])

            else:

                st.info(
                    "No activity history recorded yet."
                )


# ==========================================
# STANDALONE TEST
# ==========================================

if __name__ == "__main__":

    st.set_page_config(
        page_title="Ticket Management",
        layout="wide"
    )

    show_ticket_manager()
