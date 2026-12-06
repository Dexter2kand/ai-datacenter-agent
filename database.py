
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "datacenter.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS equipment (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                manufacturer TEXT,
                model TEXT,
                location TEXT,
                status TEXT DEFAULT 'Operational'
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                equipment_id INTEGER NOT NULL,
                alarm_code TEXT,
                symptoms TEXT NOT NULL,
                root_cause TEXT,
                corrective_action TEXT,
                contractor TEXT,
                verification_status TEXT DEFAULT 'Unverified',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (equipment_id)
                    REFERENCES equipment(id)
            )
        """)
def init_technical_knowledge():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS technical_knowledge (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                component TEXT,
                title TEXT NOT NULL,
                working_principle TEXT,
                technical_parameters TEXT,
                common_faults TEXT,
                troubleshooting TEXT,
                preventive_maintenance TEXT,
                safety_requirements TEXT,
                source TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

def add_equipment(name, category, manufacturer, model, location):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO equipment
            (name, category, manufacturer, model, location)
            VALUES (?, ?, ?, ?, ?)
        """, (name, category, manufacturer, model, location))


def get_equipment():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM equipment ORDER BY id DESC"
        ).fetchall()
        return [dict(row) for row in rows]


def add_incident(
    equipment_id, alarm_code, symptoms,
    root_cause="", corrective_action="",
    contractor="", verification_status="Unverified"
):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO incidents (
                equipment_id, alarm_code, symptoms,
                root_cause, corrective_action,
                contractor, verification_status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            equipment_id, alarm_code, symptoms,
            root_cause, corrective_action,
            contractor, verification_status
        ))


def get_incidents():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                incidents.*,
                equipment.name AS equipment_name,
                equipment.category AS category
            FROM incidents
            JOIN equipment
                ON incidents.equipment_id = equipment.id
            ORDER BY incidents.id DESC
        """).fetchall()
        return [dict(row) for row in rows]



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
            "ticket_number": "TEXT",
            "title": "TEXT",
            "ticket_type": "TEXT DEFAULT 'Incident'",
            "status": "TEXT DEFAULT 'Open'",
            "priority": "TEXT DEFAULT 'Medium'",
            "assigned_to": "TEXT",
            "sla_hours": "INTEGER DEFAULT 24",
            "updated_at": "TEXT",
            "resolved_at": "TEXT",
            "closed_at": "TEXT",
            "downtime_minutes": "REAL"
        }

        for name, definition in new_columns.items():
            if name not in columns:
                conn.execute(
                    f"ALTER TABLE incidents "
                    f"ADD COLUMN {name} {definition}"
                )

        conn.execute("""
            UPDATE incidents
            SET ticket_number = printf('INC-%05d', id)
            WHERE ticket_number IS NULL
        """)

        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_ticket_number
            ON incidents(ticket_number)
        """)

        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS
            assign_ticket_number
            AFTER INSERT ON incidents
            WHEN NEW.ticket_number IS NULL
            BEGIN
                UPDATE incidents
                SET ticket_number = printf('INC-%05d', NEW.id)
                WHERE id = NEW.id;
            END
        """)

        conn.execute("""
            UPDATE incidents
            SET title = COALESCE(
                NULLIF(alarm_code, ''),
                'Equipment Incident'
            )
            WHERE title IS NULL
        """)

        conn.execute("""
            UPDATE incidents
            SET updated_at = created_at
            WHERE updated_at IS NULL
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS ticket_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                old_status TEXT,
                new_status TEXT,
                technician TEXT,
                notes TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (ticket_id)
                    REFERENCES incidents(id)
            )
        """)


def create_ticket(
    equipment_id,
    title,
    symptoms,
    alarm_code="",
    ticket_type="Incident",
    priority="Medium",
    assigned_to="",
    sla_hours=24
):
    with get_connection() as conn:

        cursor = conn.execute("""
            INSERT INTO incidents (
                equipment_id,
                title,
                symptoms,
                alarm_code,
                ticket_type,
                priority,
                assigned_to,
                sla_hours,
                status,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Open',
                    CURRENT_TIMESTAMP)
        """, (
            equipment_id,
            title,
            symptoms,
            alarm_code,
            ticket_type,
            priority,
            assigned_to,
            sla_hours
        ))

        ticket_id = cursor.lastrowid

        conn.execute("""
            INSERT INTO ticket_history (
                ticket_id,
                action,
                new_status,
                technician,
                notes
            )
            VALUES (?, 'Ticket Created', 'Open', ?, ?)
        """, (
            ticket_id,
            assigned_to,
            symptoms
        ))

        return ticket_id


def get_tickets():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                incidents.*,
                equipment.name AS equipment_name,
                equipment.category AS category,
                equipment.location AS location
            FROM incidents
            JOIN equipment
                ON incidents.equipment_id = equipment.id
            ORDER BY incidents.id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def update_ticket_status(
    ticket_id,
    new_status,
    technician="",
    notes=""
):
    transitions = {
        "Open": ["In Progress"],
        "In Progress": ["Resolved"],
        "Resolved": ["Verified", "In Progress"],
        "Verified": ["Closed", "In Progress"],
        "Closed": ["Open"]
    }

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        ticket = conn.execute("""
            SELECT status
            FROM incidents
            WHERE id = ?
        """, (ticket_id,)).fetchone()

        if ticket is None:
            raise ValueError("Ticket not found")

        old_status = ticket["status"]

        if new_status not in transitions.get(old_status, []):
            raise ValueError("Invalid status transition")

        conn.execute("""
            UPDATE incidents
            SET status = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (new_status, ticket_id))

        if new_status == "Resolved":
            conn.execute("""
                UPDATE incidents
                SET resolved_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (ticket_id,))

        if new_status == "Verified":
            conn.execute("""
                UPDATE incidents
                SET verification_status = 'Verified'
                WHERE id = ?
            """, (ticket_id,))

        if new_status == "Closed":
            conn.execute("""
                UPDATE incidents
                SET closed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (ticket_id,))

        if new_status in ("Open", "In Progress"):
            conn.execute("""
                UPDATE incidents
                SET resolved_at = NULL,
                    closed_at = NULL,
                    verification_status = 'Unverified'
                WHERE id = ?
            """, (ticket_id,))

        conn.execute("""
            INSERT INTO ticket_history (
                ticket_id,
                action,
                old_status,
                new_status,
                technician,
                notes
            )
            VALUES (?, 'Status Changed', ?, ?, ?, ?)
        """, (
            ticket_id,
            old_status,
            new_status,
            technician,
            notes
        ))


def get_ticket_history(ticket_id):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT *
            FROM ticket_history
            WHERE ticket_id = ?
            ORDER BY id ASC
        """, (ticket_id,)).fetchall()

        return [dict(row) for row in rows]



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
            "ticket_number": "TEXT",
            "title": "TEXT",
            "ticket_type": "TEXT DEFAULT 'Incident'",
            "status": "TEXT DEFAULT 'Open'",
            "priority": "TEXT DEFAULT 'Medium'",
            "assigned_to": "TEXT",
            "sla_hours": "INTEGER DEFAULT 24",
            "updated_at": "TEXT",
            "resolved_at": "TEXT",
            "closed_at": "TEXT",
            "downtime_minutes": "REAL"
        }

        for name, definition in new_columns.items():
            if name not in columns:
                conn.execute(
                    f"ALTER TABLE incidents "
                    f"ADD COLUMN {name} {definition}"
                )

        conn.execute("""
            UPDATE incidents
            SET ticket_number = printf('INC-%05d', id)
            WHERE ticket_number IS NULL
        """)

        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_ticket_number
            ON incidents(ticket_number)
        """)

        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS
            assign_ticket_number
            AFTER INSERT ON incidents
            WHEN NEW.ticket_number IS NULL
            BEGIN
                UPDATE incidents
                SET ticket_number = printf('INC-%05d', NEW.id)
                WHERE id = NEW.id;
            END
        """)

        conn.execute("""
            UPDATE incidents
            SET title = COALESCE(
                NULLIF(alarm_code, ''),
                'Equipment Incident'
            )
            WHERE title IS NULL
        """)

        conn.execute("""
            UPDATE incidents
            SET updated_at = created_at
            WHERE updated_at IS NULL
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS ticket_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                old_status TEXT,
                new_status TEXT,
                technician TEXT,
                notes TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (ticket_id)
                    REFERENCES incidents(id)
            )
        """)


def create_ticket(
    equipment_id,
    title,
    symptoms,
    alarm_code="",
    ticket_type="Incident",
    priority="Medium",
    assigned_to="",
    sla_hours=24
):
    with get_connection() as conn:

        cursor = conn.execute("""
            INSERT INTO incidents (
                equipment_id,
                title,
                symptoms,
                alarm_code,
                ticket_type,
                priority,
                assigned_to,
                sla_hours,
                status,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Open',
                    CURRENT_TIMESTAMP)
        """, (
            equipment_id,
            title,
            symptoms,
            alarm_code,
            ticket_type,
            priority,
            assigned_to,
            sla_hours
        ))

        ticket_id = cursor.lastrowid

        conn.execute("""
            INSERT INTO ticket_history (
                ticket_id,
                action,
                new_status,
                technician,
                notes
            )
            VALUES (?, 'Ticket Created', 'Open', ?, ?)
        """, (
            ticket_id,
            assigned_to,
            symptoms
        ))

        return ticket_id


def get_tickets():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                incidents.*,
                equipment.name AS equipment_name,
                equipment.category AS category,
                equipment.location AS location
            FROM incidents
            JOIN equipment
                ON incidents.equipment_id = equipment.id
            ORDER BY incidents.id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def update_ticket_status(
    ticket_id,
    new_status,
    technician="",
    notes=""
):
    transitions = {
        "Open": ["In Progress"],
        "In Progress": ["Resolved"],
        "Resolved": ["Verified", "In Progress"],
        "Verified": ["Closed", "In Progress"],
        "Closed": ["Open"]
    }

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        ticket = conn.execute("""
            SELECT status
            FROM incidents
            WHERE id = ?
        """, (ticket_id,)).fetchone()

        if ticket is None:
            raise ValueError("Ticket not found")

        old_status = ticket["status"]

        if new_status not in transitions.get(old_status, []):
            raise ValueError("Invalid status transition")

        conn.execute("""
            UPDATE incidents
            SET status = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (new_status, ticket_id))

        if new_status == "Resolved":
            conn.execute("""
                UPDATE incidents
                SET resolved_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (ticket_id,))

        if new_status == "Verified":
            conn.execute("""
                UPDATE incidents
                SET verification_status = 'Verified'
                WHERE id = ?
            """, (ticket_id,))

        if new_status == "Closed":
            conn.execute("""
                UPDATE incidents
                SET closed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (ticket_id,))

        if new_status in ("Open", "In Progress"):
            conn.execute("""
                UPDATE incidents
                SET resolved_at = NULL,
                    closed_at = NULL,
                    verification_status = 'Unverified'
                WHERE id = ?
            """, (ticket_id,))

        conn.execute("""
            INSERT INTO ticket_history (
                ticket_id,
                action,
                old_status,
                new_status,
                technician,
                notes
            )
            VALUES (?, 'Status Changed', ?, ?, ?, ?)
        """, (
            ticket_id,
            old_status,
            new_status,
            technician,
            notes
        ))


def get_ticket_history(ticket_id):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT *
            FROM ticket_history
            WHERE ticket_id = ?
            ORDER BY id ASC
        """, (ticket_id,)).fetchall()

        return [dict(row) for row in rows]


if __name__ == "__main__":
    init_database()
    init_technical_knowledge()
    init_ticket_system()

    print("Data Center database initialized successfully!")
    print("Ticket Management System initialized successfully!")
