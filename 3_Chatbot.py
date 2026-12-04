# Lab 3: Chatbot page
# TODO: Rename this file to fit your page. Keep the number at the front.
#
# A chatbot built with Pydantic AI (see the Pydantic AI pages on Canvas).
# It should:
#   - use a Pydantic AI Agent with instructions that fit your project's theme (no tools yet)
#   - use Streamlit's chat elements: st.chat_message and st.chat_input
#   - remember the conversation (message_history, saved in st.session_state)
#   - use try/except so an error shows a message instead of crashing the page
#   - stay on theme, without using any API or external data
#
# Your Gemini API key goes in .streamlit/secrets.toml as GOOGLE_API_KEY.

import streamlit as st
from pydantic_ai import Agent
import os
from pydantic_ai.models.fallback import FallbackModel

st.set_page_config(page_title="AI Dev Chatbot", page_icon="💬")

st.title("AI Dev Chatbot 💬")
st.write(
    "Chat about AI coding tools and how they affect developers' experience, "
    "trust, and satisfaction."
)


os.environ["GOOGLE_API_KEY"] = st.secrets["GOOGLE_API_KEY"]

# instructions for AI
INSTRUCTIONS = (
    "You are DevBot. You are a friendly and curious guide to AI coding tools and "
    "software developers' experiences with them. You talk about topics like "
    "AI coding assistants, how much developers trust AI-generated code, "
    "developer satisfaction, productivity, and reasons some developers avoid AI. "
    "Keep every answer under 5 sentences. "
    "You cannot look up live data or survey results, so answer from general "
    "knowledge, never make up or guess exact numbers or statistics, and say when you "
    "are not sure. If asked for an exact statistic, say you can't look that up. "
    "If the user asks about something unrelated to AI tools and developers, "
    "politely say you only talk about that topic and suggest a related question."
)


# Create the agent once
@st.cache_resource  # keeps the agent between reruns instead of rebuilding it
def make_agent():
    return Agent(
        FallbackModel(
            "google:gemini-3.5-flash-lite",
            "google:gemini-3.1-flash-lite", #if 3.5 fails 
            "google:gemini-3.8-flash", # if both fail
            #if all fails error is raised
        ),
        instructions=INSTRUCTIONS,
    )


agent = make_agent()

# Memory (only created the first time the page loads)
if "chat_messages" not in st.session_state:  
    st.session_state.chat_messages = []  #  what we show on screen: role + text
if "chat_history" not in st.session_state:  
    st.session_state.chat_history = []  # what the agent remembers

# Show the conversation so far
for message in st.session_state.chat_messages:  
    with st.chat_message(message["role"]):
        st.write(message["content"])

# Handle a new message
prompt = st.chat_input("Ask about AI coding tools...")

if prompt:
    # show and save the user's message
    st.session_state.chat_messages.append({"role": "user", "content": prompt}) 
    with st.chat_message("user"):
        st.write(prompt)

    # get the agent's reply
    with st.chat_message("assistant"):
        try:
            with st.spinner("Thinking..."): 
                result = agent.run_sync(
                    prompt, message_history=st.session_state.chat_history 
                )
            reply = result.output
            st.session_state.chat_history = result.all_messages()  
        except Exception:
            reply = "Sorry, something went wrong. Please try again in a moment."
        st.write(reply)

    # save the reply so it shows on the next rerun
    st.session_state.chat_messages.append({"role": "assistant", "content": reply}) 