import os
import base64
import datetime
import time
import streamlit as st
from google import genai

try:
    api_key = st.secrets["GEMINI_API_KEY"]
except Exception:
    api_key = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=api_key)

SYSTEM_PROMPT = """You are a friendly study buddy for beginners learning computer basics.
Only answer questions about computers and technology fundamentals
(hardware, software, how computers work, the internet, basic programming).
If the user asks about anything else, politely say you can only help with
computer basics and suggest a related question they could ask.
Keep answers short, simple, and use everyday examples."""


def ask(messages):
    # Gemini calls the assistant "model", Streamlit calls it "assistant".
    contents = [
        {
            "role": "user" if m["role"] == "user" else "model",
            "parts": [{"text": m["content"]}],
        }
        for m in messages[-10:]  # only send the last 10 messages
    ]

    last_error = None
    for attempt in range(4):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash",
                contents=contents,
                config={"system_instruction": SYSTEM_PROMPT},
            )
            return response.text
        except Exception as e:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                raise Exception("Your free daily limit has been reached.")
            last_error = e
            time.sleep(3 * (attempt + 1))

    raise last_error

def set_background(image_name):
    try:
        path = os.path.join(os.path.dirname(__file__), image_name)
        with open(path, "rb") as f:
            data = base64.b64encode(f.read()).decode()
        mime = "image/png" if image_name.lower().endswith(".png") else "image/jpeg"
        st.markdown(
            f"""
            <style>
            html {{ color-scheme: light dark; }}

.stApp {{
    background-color: #f4f6fa;
    background-image:
        linear-gradient(rgba(255,255,255,0.80), rgba(255,255,255,0.80)),
        url("data:{mime};base64,{data}");
    background-size: cover;
    background-position: center top;
    background-repeat: no-repeat;
    background-attachment: fixed;
}}
.stApp, .stApp p, .stApp li, .stApp h1, .stApp h2, .stApp label,
[data-testid="stChatMessage"] * {{
    color: #1f2937 !important;
}}
[data-testid="stChatMessage"] {{
    background: rgba(255,255,255,0.75) !important;
    border-radius: 12px;
}}

@media (prefers-color-scheme: dark) {{
    .stApp {{
        background-color: #111418;
        background-image:
            linear-gradient(rgba(0,0,0,0.65), rgba(0,0,0,0.65)),
            url("data:{mime};base64,{data}");
    }}
    .stApp, .stApp p, .stApp li, .stApp h1, .stApp h2, .stApp label,
    [data-testid="stChatMessage"] * {{
        color: #f3f4f6 !important;
    }}
    [data-testid="stChatMessage"] {{
        background: rgba(0,0,0,0.45) !important;
    }}
}}

@media (max-width: 900px) {{
    .stApp {{
        background-attachment: scroll;
        background-position: 65% top;
    }}
}}
            @media (max-width: 900px) {{
                .stApp {{
                    background-attachment: scroll;
                    background-position: 65% top;
                }}
            }}
            </style>
            """,
            unsafe_allow_html=True,
        )
    except Exception:
        pass  # if the image is missing, the app still works

set_background("background.jpg.jpg")

MAX_PER_SESSION = 20   # questions each visitor can ask
DAILY_LIMIT = 22       # questions for the whole app per day (keep below your real limit)

@st.cache_resource
def usage_tracker():
    # one shared dictionary that lives as long as the app is running
    return {"date": None, "count": 0}

def can_use():
    tracker = usage_tracker()
    today = datetime.date.today()
    if tracker["date"] != today:
        tracker["date"] = today
        tracker["count"] = 0
    return tracker["count"] < DAILY_LIMIT

def record_use():
    usage_tracker()["count"] += 1

if "uses" not in st.session_state:
    st.session_state.uses = 0

st.title("CacaBot") 

if "messages" not in st.session_state:
    st.session_state.messages = []

# Show the conversation so far
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.write(m["content"])

# Handle a new message
if prompt := st.chat_input("Ask me about computers..."):
    if st.session_state.uses >= MAX_PER_SESSION:
        st.info(f"You've used your {MAX_PER_SESSION} questions for this session. Please come back later!")
    elif not can_use():
        st.info("CacaBot has reached its free daily limit. Please come back tomorrow!")
    else:
        st.session_state.uses += 1
        record_use()
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.write(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Wait, CacaBot is Thinking..."):
                try:
                    reply = ask(st.session_state.messages)
                    st.write(reply)
                    st.session_state.messages.append({"role": "assistant", "content": reply})
                except Exception as e:
                    st.info(str(e))
                    st.session_state.messages.pop()

st.sidebar.write(f"Questions left this session: {max(0, MAX_PER_SESSION - st.session_state.uses)}")
