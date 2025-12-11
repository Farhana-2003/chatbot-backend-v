# ---------------------
# Chatbot Function
# ---------------------
from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
import sqlite3
from transformers import BlenderbotTokenizer, BlenderbotForConditionalGeneration

# ---------------------
# Database setup
# ---------------------
conn = sqlite3.connect("chat.db", check_same_thread=False)
cur = conn.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS chat (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender TEXT,
    message TEXT
)
""")
conn.commit()

# ---------------------
# FastAPI setup
# ---------------------
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # allow all origins or specify your frontend origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------
# Pydantic schema
# ---------------------
class Message(BaseModel):
    text: str

# ---------------------
# Load BlenderBot model
# ---------------------
model_name = "facebook/blenderbot-400M-distill"
tokenizer = BlenderbotTokenizer.from_pretrained(model_name)
model = BlenderbotForConditionalGeneration.from_pretrained(model_name)

# ---------------------
# Chatbot function
# ---------------------
def chatbot_response(user_msg):
    # Fetch last 5 messages from DB for context
    cur.execute("SELECT sender, message FROM chat ORDER BY id DESC LIMIT 5")
    recent = cur.fetchall()[::-1]  # chronological order

    # Build context for AI
    prompt = ""
    for sender, message in recent:
        prompt += f"{sender}: {message}\n"
    prompt += f"user: {user_msg}\n"

    # Generate AI response
    input_ids = tokenizer.encode(prompt, return_tensors="pt")
    chat_history_ids = model.generate(
        input_ids, max_length=200, pad_token_id=tokenizer.eos_token_id
    )
    response = tokenizer.decode(chat_history_ids[0], skip_special_tokens=True)
    return response.strip()

# ---------------------
# API Endpoints
# ---------------------
@app.get("/history")
def get_history():
    cur.execute("SELECT sender, message FROM chat ORDER BY id")
    rows = cur.fetchall()
    return [{"sender": r[0], "message": r[1]} for r in rows]

@app.post("/chat")
def chat(msg: Message):
    user_msg = msg.text

    # Save user message
    cur.execute("INSERT INTO chat (sender, message) VALUES (?, ?)", ("user", user_msg))
    conn.commit()

    # Get AI response
    bot_msg = chatbot_response(user_msg)

    # Save AI message
    cur.execute("INSERT INTO chat (sender, message) VALUES (?, ?)", ("bot", bot_msg))
    conn.commit()

    # Return full conversation history
    cur.execute("SELECT sender, message FROM chat ORDER BY id")
    rows = cur.fetchall()
    history = [{"sender": r[0], "message": r[1]} for r in rows]

    return {"reply": bot_msg, "history": history}
