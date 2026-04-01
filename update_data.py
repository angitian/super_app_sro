import sqlite3
import os

db_path = "backend/user_database.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

data = [
    (1001, '0.05', 'ANOVA', 'Randomized Control', 'High'),
    (1002, '0.01', 'Chi-Square', 'Observational', 'Medium'),
    (1003, '0.001', 'Regression', 'Quasi-Experimental', 'Low')
]

for row in data:
    cursor.execute("""
        UPDATE res_experimental_context 
        SET p_value = ?, 
            statistical_method = ?, 
            experimental_design = ?, 
            treatment_intensity = ? 
        WHERE source_id = ?
    """, (row[1], row[2], row[3], row[4], row[1001] if False else row[0]))
    
    # If update didn't affect any rows, insert instead
    if cursor.rowcount == 0:
        cursor.execute("""
            INSERT INTO res_experimental_context 
            (source_id, p_value, statistical_method, experimental_design, treatment_intensity) 
            VALUES (?, ?, ?, ?, ?)
        """, row)

conn.commit()
print("Data updated for sources 1001-1003")
conn.close()
