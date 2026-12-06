from database import get_connection, init_technical_knowledge

init_technical_knowledge()

with get_connection() as conn:
    conn.execute("""
        INSERT INTO technical_knowledge (
            category,
            component,
            title,
            working_principle,
            technical_parameters,
            common_faults,
            troubleshooting,
            preventive_maintenance,
            safety_requirements,
            source
        )
        SELECT ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
        WHERE NOT EXISTS (
            SELECT 1 FROM technical_knowledge
            WHERE category = 'UPS'
            AND title = 'Online Double Conversion UPS'
        )
    """, (
        "UPS",
        "Power System",
        "Online Double Conversion UPS",
        "AC is converted to DC by the rectifier. "
        "The inverter converts DC back to AC.",
        "Input voltage, output voltage, frequency, "
        "load percentage, battery SOC, temperature, runtime.",
        "Battery degradation, overload, inverter fault, "
        "rectifier fault, overheating.",
        "Review alarms, monitoring data and manufacturer "
        "documentation. Escalate to qualified personnel.",
        "Battery inspection, cooling inspection, "
        "alarm history review and scheduled testing.",
        "Authorized personnel only. Follow electrical "
        "safety procedures and manufacturer instructions.",
        "General engineering knowledge - not yet validated "
        "against manufacturer documentation."
    ))

print("UPS knowledge imported successfully!")