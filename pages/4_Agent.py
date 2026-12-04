# Lab 4: Agent page
# TODO: Rename this file to fit your page. Keep the number at the front.
#
# Your chatbot again, but now the agent can call your own Python functions as tools
# (see "Giving Your Agent Tools" on Canvas).
# It should:
#   - include at least 2 data-processing functions for your API, written by you, with type
#     hints and docstrings (the agent reads these to decide when to use each tool)
#   - include at least 2 extra tools, which you may build with help from AI. Base these tools
#     on the "cool things to do" in your Dream Project Plan (see "Building Tools for Your Plan" on Canvas)
#   - leave a comment on each tool, and any other code, that AI helped you write
#   - give your tools to a Pydantic AI Agent with tools=[...]
#   - use Streamlit's chat elements, remember the conversation, and use try/except
#   - show what the agent did: which tools it called, and a display of their results
#     (see "Displaying What the Agent Does" on Canvas)

import requests # Import requests so Python can make requests to websites or APIs



# Your tools go here (You must define your tools before your agent!):
import json #survey can read data from JSON file
import os


import altair as alt
import pandas as pd
import streamlit as st
from pydantic_ai import Agent
from pydantic_ai.messages import ToolCallPart, ToolReturnPart
from pydantic_ai.models.fallback import FallbackModel

st.set_page_config(page_title="AI Dev Agent", page_icon="🛠️")
# Get the Google API key from Streamlit secrets so the AI can work
os.environ["GOOGLE_API_KEY"] = st.secrets["GOOGLE_API_KEY"]

#code for the tools- loads and organizes survey data)
def load_survey() -> dict: #opens the survey JSON file and turns it into a dict 
    with open("ai.json", encoding="utf-8") as f:
        return json.load(f)


# connects each survey question code to a description
TOPICS = {
    "AISentiment": "Attitude toward AI tools (groups by work experience)",
    "AITrust": "Trust in AI output (groups by work experience)",
    "AISelect": "Types of AI tools used at work (groups by work experience)",
    "AICodeAgent": "Coding assistants used in the past year vs. wanted in the next 6 months",
    "AIComplex": "How well AI handles complex tasks (groups by AI usage frequency)",
    "AIAvoid": "Reasons developers avoid AI",
    "AIToolSwitch": "Why developers switched AI tools",
    "AIDaily": "Hours per day developers use AI",
    "AIUse": "How organizations use AI",
}

#gets info for one suvey questio
def get_rows(question_code: str):
    """Turn one survey question into a list of rows. Returns (rows, group names)."""
    key = None
    # Start with no matching question code
    for k in TOPICS:  # Check whether the code matches the user's question
        if k.lower() == question_code.strip().lower():
            key = k

    if key is None:
        return None, None
    #loads survey data and get info
    question = load_survey()[key]
    # Get the different groups that answered the question
    slices = question["meta"]["slices"]
    rows = []
    for item in question["data"]:
        s = slices[item["slice"]] # Find which group the answer belongs to
        rows.append({  # Add the answer information to the rows list
            "group": s["slice_value"],
            "answer": item["response"],
            "count": item["count"],
            "percent": round(item["count"] / s["n"] * 100, 1),
        })
    return rows, [s["slice_value"] for s in slices]


def match(options: list[str], text: str): #finds an option that matches some text
    """Find the option that equals or contains the text (ignores capitals)."""
    text = text.strip().lower()
    for option in options:
        if option.lower() == text:
            return option
    for option in options:
        if text and text in option.lower():
            return option
    return None

#DATA PROCESSING TOOL 
#lists available survey questions for the AI
def list_survey_questions() -> list[dict]:
    """List the survey questions that can be looked up, with their codes and topics.
    Use this first if you are not sure which question code to use."""
    return [{"code": code, "topic": topic} for code, topic in TOPICS.items()]

#DATA PROCESSING TOOL 
#gets the survey results for a specific question and group
def get_survey_results(question_code: str, group: str = "") -> list[dict]:
    """Get the percent of developers who gave each answer to one survey question.

    Args:
        question_code: A code from list_survey_questions, such as "AITrust".
        group: Which group of developers, such as "1 - 5 yrs work exp" or
            "16+ yrs work exp". Leave empty for the default group.
    """
    rows, groups = get_rows(question_code)
    if rows is None:
        return [{"error": f"Unknown question code. Valid codes: {list(TOPICS)}"}]
    # Find the requested group
    #use first group ifnone
    chosen = match(groups, group) if group else groups[0]
    if chosen is None:
        return [{"error": f"Unknown group. Valid groups: {groups}"}]
    return [
        {"answer": r["answer"], "count": r["count"], "percent": r["percent"]}
        for r in rows if r["group"] == chosen
    ]
#DATA PROCESSING TOOL 
#looks up statistics about one AI coding tool
def get_coding_tool_stats(tool_name: str) -> list[dict]:
    """Look up one AI coding tool by name (like "Cursor" or "GitHub Copilot") and
    return the percent of developers who used it in the past year and the percent
    who want to use it in the next 6 months."""
    rows, _ = get_rows("AICodeAgent") # Gets the survey results
    names = sorted({r["answer"] for r in rows})
    tool = match(names, tool_name)
    if tool is None:
        return [{"error": f"Tool not found. Available tools: {names}"}]
    labels = {"Used": "Used in past year", "Want to use": "Want to use next 6 months"}
    return [
        {"tool": tool, "measure": labels.get(r["group"], r["group"]), "percent": r["percent"]}
        for r in rows if r["answer"] == tool
    ]

#EXTRA TOOL
# compares answers between different developer groups
def compare_groups(question_code: str, answer: str) -> list[dict]:
    """Compare how often one answer was chosen by each group of developers
    (for example, whether newer or more experienced developers trust AI more).

    Args:
        question_code: A code from list_survey_questions, such as "AITrust".
        answer: Part of the answer text, such as "easily verify" or "Very favorable".
    """
    rows, _ = get_rows(question_code) ## Get the survey results for the selected question
    if rows is None:
        return [{"error": f"Unknown question code. Valid codes: {list(TOPICS)}"}]
    answers = sorted({r["answer"] for r in rows})
    found = match(answers, answer)
    if found is None:
        return [{"error": f"Answer not found. Available answers: {answers}"}]
    return [
        {"group": r["group"], "answer": found, "percent": r["percent"]}
        for r in rows if r["answer"] == found
    ]

#EXTRA TOOL
#finds coding tools that are gaining popularity
def find_rising_tools(top_n: int = 5) -> list[dict]:
    """Find the AI coding tools that more developers want to use next than used
    them in the past year (the biggest positive gap), to spot tools gaining interest.

    Args:
        top_n: How many tools to return.
    """
    rows, _ = get_rows("AICodeAgent") 
    used = {r["answer"]: r["percent"] for r in rows if r["group"] == "Used"}
    want = {r["answer"]: r["percent"] for r in rows if r["group"] == "Want to use"}
    gaps = {} #used CLaude 
    for tool in used: 
        if tool in want:
            gaps[tool] = want[tool] - used[tool]
    # Sort the tools from biggest dif to smallest
    # Only keep the number of tools requested by top_n
    best = sorted(gaps, key=gaps.get, reverse=True)[:top_n]
    results = []
    for tool in best: #used Claude 
        # Add the percentage who used the tool in the past year
        results.append({"tool": tool, "measure": "Used in past year",
                        "percent": used[tool], "gap_points": gaps[tool]})
        # Add the percentage who want to use the tool in the next 6 months
        results.append({"tool": tool, "measure": "Want to use next 6 months",
                        "percent": want[tool], "gap_points": gaps[tool]})
    return results

#tools for the pydantic AI agent, tells AI how to behave
INSTRUCTIONS = (
    "You are DevBot, a friendly guide to the 2026 Stack Overflow Developer Survey "
    "data about AI tools. Always use your tools to get numbers, and never make up "
    "statistics. If you are unsure which question to use, call list_survey_questions "
    "first. If a tool returns an error, read it and try again with a valid value. "
    "Answer in under 6 sentences, mention the groups you compared, and only talk "
    "about AI tools and developers' experiences with them."
)


@st.cache_resource #saves the agent so it does not need to be recreated every tim
def make_agent(): 
    return Agent( # Connect the agent to Gemini, give it instructions, and provide its tools
        "google:gemini-3.5-flash-lite",
        instructions=INSTRUCTIONS,
        tools=[list_survey_questions, get_survey_results, get_coding_tool_stats,
               compare_groups, find_rising_tools],
    )


agent = make_agent()

#displays the information returned by a tool
def show_result(tool_result):
    if isinstance(tool_result, list) and tool_result and isinstance(tool_result[0], dict):
        df = pd.DataFrame(tool_result)
        if "error" in df.columns:
            st.warning(df["error"].iloc[0])
            return
        st.dataframe(df, hide_index=True) # Display the results as a table without row numbers
        if "percent" in df.columns:
            label = df.columns[0]
            chart = alt.Chart(df).mark_bar().encode(
                x=alt.X(f"{label}:N", title=None,
                        axis=alt.Axis(labelAngle=-45, labelLimit=200)),
                y=alt.Y("percent:Q", title="Percent of developers (%)"),
                tooltip=list(df.columns),  # Show the information when someone hovers over a bar
            )
            if "measure" in df.columns:
                chart = chart.encode(color="measure:N", xOffset="measure:N")
            st.altair_chart(chart, use_container_width=True)
    else:
        st.write(tool_result)


def show_assistant(message):
    st.write(message["content"])
    calls = message["tool_calls"]
    if calls:
        steps_tab, results_tab = st.tabs(["Steps", "Results"])
        with steps_tab:
            # Go through each tool the AI used
            for i, call in enumerate(calls, 1):
                st.write(f"**{i}. {call['tool']}**")
                if call["args"]: # Check whether the tool received any inputs
                    st.json(call["args"])
                else:
                    st.caption("No inputs")
        with results_tab:
            for call in calls:
                st.write(f"**{call['tool']}**")
                show_result(call["result"])

#show what the agent did
def get_tool_calls(new_messages) -> list[dict]:
    calls = {}
    for msg in new_messages:
        for part in msg.parts:
            if isinstance(part, ToolCallPart):
                calls[part.tool_call_id] = {
                    "tool": part.tool_name, "args": part.args_as_dict(), "result": None}
            elif isinstance(part, ToolReturnPart) and part.tool_call_id in calls:
                calls[part.tool_call_id]["result"] = part.content
    return list(calls.values())

#chat elements
st.title("AI Dev Agent")
st.write("Ask questions about the survey data. The agent looks things up with "
         "its tools and shows you what it did.")

with st.expander("Try asking..."):
    st.write("- How much do developers with 1-5 years of experience trust AI?")
    st.write("- Compare Cursor and Claude Code.")
    st.write("- Which coding tools are gaining interest?")
    st.write("- Do experienced developers feel more favorable toward AI?")
#remember convos
if "messages" not in st.session_state:
    st.session_state.messages = []
if "history" not in st.session_state:
    st.session_state.history = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message["role"] == "assistant":
            show_assistant(message)
        else:
            st.write(message["content"])

prompt = st.chat_input("Ask about AI tools and developers...")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)

    with st.chat_message("assistant"):
        try:
            with st.spinner("Looking things up..."):
                result = agent.run_sync(prompt, message_history=st.session_state.history)
            reply = {"role": "assistant", "content": result.output,
                     "tool_calls": get_tool_calls(result.new_messages())}
            st.session_state.history = result.all_messages()
        except Exception:
            reply = {"role": "assistant", "tool_calls": [],
                     "content": "Sorry, something went wrong. Please try again in a moment."}
        show_assistant(reply)

    st.session_state.messages.append(reply)



# Your agent goes here: