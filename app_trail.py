import wikipedia
import streamlit as st
import sqlite3
import re
import json
import time
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain.chains import LLMChain
from rapidfuzz import process, fuzz
import os

openai_api_key = os.getenv("OPENAI_API_KEY")

if "history" not in st.session_state:
    st.session_state.history = []


def get_ipl_stats_answer(user_query, db_path="ipl_data.db", openai_api_key=None):
    if openai_api_key is None:
        raise ValueError("OpenAI API key is required")

    # ---------------------------
    # HELPER FUNCTIONS
    # ---------------------------

    def get_all_players(db_path):
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT DISTINCT player_name FROM batting_stats
            UNION
            SELECT DISTINCT player_name FROM bowling_stats
        """)
        players = [row[0] for row in cursor.fetchall()]
        conn.close()
        return players

    def extract_candidate_names(query):
        matches = re.findall(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b', query)
        return matches

    def normalize_player_name_in_query(user_query, db_path, threshold=50):
        db_names = get_all_players(db_path)
        candidate_names = extract_candidate_names(user_query)
        for name in candidate_names:
            match, score, _ = process.extractOne(name, db_names, scorer=fuzz.token_sort_ratio)
            if score >= threshold:
                user_query = re.sub(rf'\b{re.escape(name)}\b', match, user_query)
        return user_query

    # ---------------------------
    # CLEAN USER QUERY
    # ---------------------------

    clean_query = normalize_player_name_in_query(user_query, db_path)

    # ---------------------------
    # LOAD SCHEMA & TEAM NAMES
    # ---------------------------

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    table_declarations = [row[0] + ";" for row in cursor.fetchall()]
    table_declarations = [re.sub(r'--.*?($|\n)', r'\1', d) for d in table_declarations]
    all_table_declarations = "\n".join(table_declarations)

    team_query = "SELECT DISTINCT(batting_team) FROM match_ball_by_ball"
    team_names = cursor.execute(team_query).fetchall()
    conn.close()

    # ---------------------------
    # PROMPT TEMPLATE - SQL
    # ---------------------------

    sql_prompt_template = PromptTemplate(
    input_variables=["query_str", "team_names", "all_table_declarations"],
    template="""
You are a master cricket statistician and SQL expert.

You are given a structured IPL cricket database with tables including:
- `batting_stats`: season-level batting data
- `bowling_stats`: season-level bowling data
- `match_ball_by_ball`: ball-by-ball match information
Other tables include match metadata and player/team details.

If user asks about multiple conditions like scoring and wickets in a match, make sure to join batting and bowling data on match_id and player_name, and use GROUP BY match_id, player_name.

When the user's question involves **multiple conditions**, such as:
- "Players who scored 50 and took 2 wickets in the same match"
- "Players who hit more than 2 sixes and bowled 3 overs"
Generate a single SQL query that satisfies **all conditions in the same match** for a player.

Key instructions:
- Use only relevant tables.
- Use JOINs on `match_id` and `player_name` to combine batting and bowling data.
- Apply filters like `runs_scored >= 50`, `wickets >= 2` **in the same query block**.
- Use `GROUP BY` if needed.
- Use subqueries if required to ensure the conditions are met per player per match.

Use the formulas where needed:
- Batting Strike Rate = (Total Runs Scored / Total Balls Faced) * 100
- Bowling Economy Rate = (Total Runs Conceded) / (Balls Bowled / 6)

TEAM NAMES:
{team_names}

Now, write a valid SQL query for:
"{query_str}"

Only use the following SQL table definitions:
{all_table_declarations}

Output ONLY the raw SQL query string. No explanations or markdown.
"""
    )


    # ---------------------------
    # GENERATE SQL QUERY
    # ---------------------------

    llm = ChatOpenAI(api_key=openai_api_key, model="gpt-4", temperature=0)
    sql_chain = LLMChain(llm=llm, prompt=sql_prompt_template)
    sql_chain_output = sql_chain.invoke({
        "query_str": clean_query,
        "team_names": team_names,
        "all_table_declarations": all_table_declarations
    })
    sql_query = sql_chain_output.get("text", "").strip() if isinstance(sql_chain_output, dict) else sql_chain_output.strip()

    # ---------------------------
    # FALLBACK CHAIN PROMPT
    # ---------------------------

    web_fallback_prompt = PromptTemplate(
        input_variables=["query_str"],
        template="""
You are a seasoned IPL cricket analyst with deep insight into match history and player performance.

If a database query doesn’t provide exact match-level stats, provide a knowledgeable, confident answer by:
- Mentioning **players who are known** to have achieved the feat.
- Adding **specific match instances** if you recall them.
- Suggesting **other likely candidates** based on their all-round capabilities.
do not mention outdated cutoffs  'like up to 2023'

USER QUERY:
"{query_str}"

Present your answer in clear, natural language without referencing the database or internal failures.

"""
    )
    web_fallback_chain = LLMChain(llm=llm, prompt=web_fallback_prompt)

    # ---------------------------
    # EXECUTE SQL & HANDLE FALLBACK
    # ---------------------------

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    try:
        sql_result = cursor.execute(sql_query).fetchall()
        conn.close()

        answer_prompt_template = PromptTemplate(
            input_variables=["query_str", "json_table", "sql_query"],
            template="""
You are a cricket stats guru.
You are answering questions about Indian Premier League stats. Use the following to answer to the best of your ability.
Use natural language in your answer – you can be funny, witty, or sarcastic if required.

USER QUERY: {query_str}

JSON table:
{json_table}

This table was generated by the following SQL query:
{sql_query}

Answer ONLY using the information in the table and the SQL query, and if the
table does not provide the information to answer the question, answer
"No Information".
"""
        )

        answer_chain = LLMChain(llm=llm, prompt=answer_prompt_template)
        answer_chain_output = answer_chain.invoke({
            "query_str": user_query,
            "json_table": json.dumps(sql_result),
            "sql_query": sql_query
        })
        final_answer = answer_chain_output.get("text", "").strip() if isinstance(answer_chain_output, dict) else answer_chain_output.strip()

    except Exception:
        conn.close()
        # Fallback to LLM
        fallback_response = web_fallback_chain.invoke({"query_str": user_query})
        fallback_answer = fallback_response.get("text", "").strip() if isinstance(fallback_response, dict) else fallback_response.strip()

        # If LLM fails, fallback to Wikipedia
        if fallback_answer.lower().startswith("no information"):
            try:
                final_answer = wikipedia.summary(user_query, sentences=2)
            except Exception:
                final_answer = "Sorry, we couldn't retrieve an answer from the database or the web."
        else:
            final_answer = fallback_answer

    return final_answer


# ---------------------------
# Streamlit App Interface
# ---------------------------
st.image("ipl_logo.png", width=50)
st.title("IPL Stats Explorer")
st.caption("Leveraging RAG for Scalable Exploration of IPL Cricket Data")
st.write("Ask your IPL query and get statistics!")
st.write("Example queries: Who are the top 5 run-scorers in IPL 2021?, Who are the top 10 bowlers with lowest economy rate in IPL history with a minimum of 1000 balls bowled?")
st.write("Note: When querying stats about players use their full name. Example – Virat Kohli, MS Dhoni")

user_query = st.text_area("Enter your IPL query:", height=150)
if not openai_api_key:
    st.error("OpenAI API key not found. Please set OPENAI_API_KEY.")
    st.stop()


if st.button("Get Answer"):
    if user_query:
        with st.spinner("Processing..."):
            start_time=time.time()
            answer = get_ipl_stats_answer(user_query, openai_api_key=openai_api_key)
            end_time=time.time()
            latency=round(end_time - start_time, 2)
        st.subheader("Answer:")
        st.write(answer)
        st.markdown(f"**Response Time:**{latency} seconds")

        # 👇 INSERT THIS HERE
        feedback = st.radio("Was this answer helpful?", ["Yes", "No"], key=user_query)
        if st.button("Submit Feedback"):
            import csv, time
            with open("query_feedback_log.csv", "a", newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([user_query, 1 if feedback == "Yes" else 0, round(time.time(), 2)])
            st.success("Thank you for your feedback!")
        import csv
        with open("latency_log.csv","a",newline="") as f:
            writer=csv.writer(f)
            writer.writerow([user_query, latency])
        st.session_state.history.append((user_query, answer))
        if st.session_state.history:
            st.markdown("---")
            st.subheader("Previous Queries in This Session:")
            for i, (q, a) in enumerate(reversed(st.session_state.history[-5:]), 1):
                with st.expander(f"{i}. {q}"):
                    st.write(a)

            if st.button("Clear History"):
                st.session_state.history = []

    else:
        st.error("Please enter a query.")

