
import streamlit as st

TRANSLATIONS = {
    "Dashboard": "Übersicht",
    "Infrastructure Simulator": "Infrastruktursimulator",
    "Equipment Registry": "Anlagenverwaltung",
    "Ticket Management": "Ticketverwaltung",
    "Technical Knowledge Base": "Technische Wissensdatenbank",
    "AI Troubleshooting": "KI-gestützte Fehlerdiagnose",
    "RAG Knowledge Assistant": "KI-Wissensassistent",

    # Dashboard
    "Total Equipment": "Anlagen gesamt",
    "Operational": "Betriebsbereit",
    "Total Incidents": "Störungen gesamt",
    "Verified Repairs": "Geprüfte Reparaturen",
    "Equipment by Category": "Anlagen nach Kategorie",
    "Recent Incidents": "Aktuelle Störungen",
    "Electrical Infrastructure": "Elektrische Infrastruktur",
    "Cooling Infrastructure": "Kühlinfrastruktur",

    # Equipment
    "Equipment Name": "Anlagenname",
    "Category": "Kategorie",
    "Manufacturer": "Hersteller",
    "Model": "Modell",
    "Location": "Standort",
    "Add Equipment": "Anlage hinzufügen",
    "Registered Equipment": "Registrierte Anlagen",
    "Equipment": "Anlage",
    "Status": "Status",
    "Server": "Server",
    "Generator": "Notstromgenerator",
    "Battery": "Batterie",
    "Chiller": "Kältemaschine",
    "Network": "Netzwerk",
    "Other": "Sonstige",

    # Ticket Management
    "Ticket Management System": "Ticketverwaltungssystem",
    "Total Tickets": "Tickets gesamt",
    "Ticket Overview": "Ticketübersicht",
    "Create Ticket": "Ticket erstellen",
    "Create New Ticket": "Neues Ticket erstellen",
    "Manage Ticket": "Ticket bearbeiten",
    "Manage Existing Ticket": "Bestehendes Ticket bearbeiten",
    "Ticket Title": "Tickettitel",
    "Ticket Type": "Tickettyp",
    "Priority": "Priorität",
    "Assigned To": "Zuständig",
    "Alarm Code": "Alarmcode",
    "SLA Hours": "SLA-Frist (Stunden)",
    "Search Tickets": "Tickets suchen",
    "Select Ticket": "Ticket auswählen",
    "Current Status": "Aktueller Status",
    "Update Status": "Status ändern",
    "Update Priority": "Priorität ändern",
    "Technician Name": "Name des Technikers",
    "Root Cause": "Fehlerursache",
    "Corrective Action": "Korrekturmaßnahme",
    "Activity Notes": "Bearbeitungsnotizen",
    "Activity Timeline": "Bearbeitungsverlauf",
    "Save Ticket Update": "Änderungen speichern",
    "Problem Description / Symptoms": "Fehlerbeschreibung / Symptome",
    "Export Tickets CSV": "Tickets als CSV exportieren",
    "Active Critical": "Aktive kritische Tickets",
    "Resolved / Closed": "Behoben / Geschlossen",
    "Created": "Erstellt am",
    "Symptoms": "Fehlersymptome",
    "Not recorded": "Nicht erfasst",

    # Status
    "All": "Alle",
    "Open": "Offen",
    "In Progress": "In Bearbeitung",
    "Resolved": "Behoben",
    "Verified": "Geprüft",
    "Unverified": "Nicht geprüft",
    "Closed": "Geschlossen",

    # Priority
    "Low": "Niedrig",
    "Medium": "Mittel",
    "High": "Hoch",
    "Critical": "Kritisch",

    # Ticket Types
    "Incident": "Störung",
    "Service Request": "Serviceanfrage",
    "Maintenance": "Wartung",
    "Change Request": "Änderungsantrag",
    "Problem": "Problem",

    # Technical Knowledge
    "Working Principle": "Funktionsprinzip",
    "Parameters": "Technische Parameter",
    "Common Faults": "Häufige Fehler",
    "Troubleshooting": "Fehlerdiagnose",
    "Preventive Maintenance": "Vorbeugende Wartung",
    "Safety": "Sicherheit",

    # Simulator
    "Virtual Data Center Lab": "Virtuelles Rechenzentrumslabor",
    "Simulation Modules": "Simulationsmodule",
    "Simulation Mode": "Simulationsmodus",
    "Interactive": "Interaktiv",
    "Select Infrastructure System": "Infrastruktursystem auswählen",
    "Start": "Starten",
    "Stop": "Stoppen",
    "Pause": "Pause",
    "Reset": "Zurücksetzen",
    "Inject Fault": "Fehler simulieren",
    "Repair": "Reparieren"
}


def language_selector():
    return st.sidebar.selectbox(
        "🌐 Sprache / Language",
        ["Deutsch", "English"],
        index=0,
        key="app_language"
    )


def tr(text):
    language = st.session_state.get(
        "app_language", "Deutsch"
    )

    if language == "Deutsch":
        return TRANSLATIONS.get(text, text)

    return text
