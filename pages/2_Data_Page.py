# Lab 3: API data page
# TODO: Rename this file to fit your page. Keep the number at the front, since it sets the
#       page's order in the sidebar (for example, 2_Pokedex.py).
#
# This page shows data from your API, processed with your own Python code. No AI on this page.
# It should have:
#   - at least 2 meaningful user inputs (for example st.selectbox, st.text_input, st.slider)
#   - at least 2 dynamic visuals that change based on the user's input: charts, displays of
#     images, or other visualizations (see the example website for examples!)


import streamlit as st
import json
import re
import pandas as pd
import altair as alt


st.set_page_config(page_title="AI Survey Explorer", page_icon="🤖")

st.title("AI Survey Explorer 🤖")
st.write(
    "Explore how developers use, trust, and feel about AI tools, using the "
    "2026 Stack Overflow Developer Survey. Pick a question and a group of "
    "developers to see how their answers compare."
)



@st.cache_data  # keeps the file in memory so it isn't re-read on every click
def load_data():
    with open("ai.json", encoding="utf-8") as f:
        return json.load(f)  # turns the JSON text into a Python dictionary


data = load_data()

# Names in website graphs -> the question codes used as keys in ai.json
QUESTIONS = {
    "Attitude toward AI tools": "AISentiment",
    "Trust in AI output": "AITrust",
    "Types of AI tools used at work": "AISelect",
    "Coding assistants used vs. wanted": "AICodeAgent",
    "How well AI handles complex tasks": "AIComplex",
    "Reasons for avoiding AI": "AIAvoid",
    "Why developers switch AI tools": "AIToolSwitch",
}

# User input 1: which survey question
label = st.selectbox("Choose a survey question:", list(QUESTIONS.keys()))
question = data[QUESTIONS[label]]

# remove HTML tags from the question text
question_text = re.sub(r"<[^>]+>", "", question["meta"]["question"]) 
# gets the question text from data
#finds every match of a pattern and replaces it
#"<[^>]+>", "" goes through the HTML and replaces it with nothing 
st.caption(question_text)

# Build ddata frame
slices = question["meta"]["slices"]  # the groups ( "1 - 5 yrs work exp")
rows = []
for item in question["data"]:
    group = slices[item["slice"]]  # "slice" = the index of the group
    rows.append({
        "group": group["slice_value"],
        "answer": item["response"],
        "count": item["count"],
        "group_size": group["n"],
    })
df = pd.DataFrame(rows) # df is just the variable for a table made with pandas

# calculate the percent from the raw counts
df["percent"] = (df["count"] / df["group_size"] * 100).round(1)

# User input 2: select group of developers
group_names = [s["slice_value"] for s in slices] # loops through each group in slices and collects its group name
if len(group_names) > 1:
    chosen_group = st.selectbox("Choose a group:", group_names)
else:
    chosen_group = group_names[0]  # only one group for this question

# User input 3: how many answers to show
max_answers = min(df["answer"].nunique(), 15) #nunique counts the number of unique values
top_n = st.slider("How many answers to show:", 3, max_answers, min(6, max_answers))

# Filter the data based on the inputs
group_df = (
    df[df["group"] == chosen_group]
    .sort_values("percent", ascending=False)  #sorts percents from highest to lowest
    .head(top_n) #keeps only first top_n rows so you get the top answsers
)
top_answers = group_df["answer"].tolist()

# Summary numbers
col1, col2 = st.columns(2)
col1.metric("Developers in this group", f"{group_df['group_size'].iloc[0]:,}")
#group_df['group_size'] is the group size column
#.iloc[0] first row’s value by position
col2.metric("Most common answer", f"{group_df['percent'].iloc[0]}%",
            help=group_df["answer"].iloc[0])
            #help adds a hover tooltip to metric that shows text of top answer
st.write(f"**Top answer:** {group_df['answer'].iloc[0]}")

# Visual 1: bar chart for the chosen group
st.subheader(f"{chosen_group}: top {top_n} answers")
bar_chart = alt.Chart(group_df).mark_bar().encode(
    x=alt.X("percent:Q", title="Percent of developers (%)"),
    y=alt.Y("answer:N", sort="-x", title=None,
            axis=alt.Axis(labelLimit=300)),
    color=alt.Color("answer:N", legend=None), 
    tooltip=["answer", "count", "percent"], # hover over a bar shows those col vals
)
st.altair_chart(bar_chart, use_container_width=True)

# Visual 2: compare groups 
st.subheader("Comparison")
if len(group_names) > 1:
    compare_df = df[df["answer"].isin(top_answers)]
    compare_chart = alt.Chart(compare_df).mark_bar().encode(
        x=alt.X("answer:N", sort=top_answers, title=None,
                axis=alt.Axis(labelAngle=-45, labelLimit=200)),
                #puts percents on x axis
                #:Q means quantitative
        y=alt.Y("percent:Q", title="Percent of developers (%)"),
        #puts answers on y axis 
        # #sort= "-" orders bars from longest to shortest
        xOffset="group:N",  # puts each group's bar side by side
        color=alt.Color("group:N", title="Group"),
        tooltip=["group", "answer", "count", "percent"],
    )
    st.altair_chart(compare_chart, use_container_width=True)

    # More analysis: how much do the groups differ on the top answer?
    top_rows = df[df["answer"] == top_answers[0]]
    spread = top_rows["percent"].max() - top_rows["percent"].min()
    highest = top_rows.loc[top_rows["percent"].idxmax(), "group"]
    st.write(
        f"For the answer **{top_answers[0]}**, the groups differ by "
        f"**{spread:.1f} percentage points**. It is highest for **{highest}**."
    )
# if only one group is selected it should just be the entire chart
else:
    pie_chart = alt.Chart(group_df).mark_arc().encode(
    # alt.Chart makes a chart from table
    #.mark_arc choses shape
    #encode cinnects cols to visual
        theta=alt.Theta("count:Q", title="Respondents"),
        color=alt.Color("answer:N", title="Answer"),
        tooltip=["answer", "count", "percent"],
    )
    st.altair_chart(pie_chart, use_container_width=True)