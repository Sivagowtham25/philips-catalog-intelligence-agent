
import streamlit as st
from src.agents.groq_agent import ask_agent


# Page configuration
st.set_page_config(
    page_title="Philips Catalog AI",
    page_icon="🤖",
    layout="wide"
)

# Header
st.title("🤖 Philips Catalog AI Assistant")
st.caption(
    "Agentic AI for product catalog, pricing, and validity queries"
)

st.divider()

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display previous messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
prompt = st.chat_input(
    "Ask about a product, option, price, or country..."
)

if prompt:
    # Display user question
    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    with st.chat_message("user"):
        st.markdown(prompt)

    # Get agent response
    with st.chat_message("assistant"):
        with st.spinner("Checking catalog and analyzing evidence..."):
            try:
                response = ask_agent(prompt)
                st.markdown(response)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": response
                })

            except Exception as error:
                st.error(f"Agent error: {error}")
