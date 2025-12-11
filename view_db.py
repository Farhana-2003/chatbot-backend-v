import sqlite3
import pandas as pd

# Path to your database file
db_path = "chat.db"

# Connect to the database
conn = sqlite3.connect(db_path)
cur = conn.cursor()

# Fetch all messages from the chat table
cur.execute("SELECT * FROM chat")
rows = cur.fetchall()

# Get column names
columns = [description[0] for description in cur.description]

# Show as a table
import pandas as pd
df = pd.DataFrame(rows, columns=columns)
print(df)

conn.close()
