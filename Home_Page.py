import streamlit as st

# Title of App
st.title("Web Development Labs 03 & 04")

# Assignment Data
# TODO: Fill out your team number, section, and team members

st.header("CS 1301")
st.subheader("Team 6, Web Development - Section C")
st.subheader("Kara Salm, Colt Cushman")

# TODO (optional): Add a group photo to the images folder and show it here, for example:
# st.image("images/group_photo.jpg")


# Introduction
# TODO: Write a quick description for all of your pages in this lab below, in the form:
#       1. **Page Name**: Description
#       2. **Page Name**: Description
#       3. **Page Name**: Description

st.write("""
Welcome to our Streamlit Web Development app! You can navigate between the pages using the sidebar to the left. The following pages are:

1. **AI data explorer**: See how developers use, trust and feel about AI tools using the 2026 Stack Overflow Development Survey.
2. **AI Dev Chatbot**: Chat with an AI assistant to answer questions about AI coding tools and developers experiences with them. This chatbot has no access to the survey data, so it answers from general knowledge and will tell you when it can't look up an exact number.
3. **AI Dev Agent**: Chat with an AI agent that contains tools that can actually access the survey data and look up the real numbers from the json file.
""")
