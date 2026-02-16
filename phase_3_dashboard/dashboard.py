import sys
import os
import streamlit as st
import pandas as pd
import sqlite3
from neo4j import GraphDatabase
import matplotlib.pyplot as plt
import seaborn as sns

# --- 1. ROBUST PATHING ---
# This ensures Python finds phase_2 regardless of where you start streamlit
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PHASE_2_PATH = os.path.join(os.path.dirname(CURRENT_DIR), "phase_2_orchestration")

if PHASE_2_PATH not in sys.path:
    sys.path.append(PHASE_2_PATH)

# --- 2. IMPORT AGENT ---
try:
    from analyst_agent import graph as analyst_agent
    import langchain_ollama # Just to verify the environment is ready
except ImportError as e:
    st.error(f"Environment Error: {e}. Run 'pip install langchain-ollama langgraph' in your venv_hud.")
    analyst_agent = None

st.set_page_config(layout="wide", page_title="Churn Investigator", page_icon="🔍")
st.title("🔍 Churn Investigator: Enterprise Risk Radar")

# --- 3. DATA FETCHING ---
@st.cache_data # Cache this so it doesn't reload on every click
def get_risk_data():
    # Revenue Data from SQL
    conn = sqlite3.connect("../data/churn_investigator.db")
    sql_df = pd.read_sql("""
        SELECT CustomerID, SUM(Price * Quantity) as TotalSpend 
        FROM transactions 
        GROUP BY CustomerID 
        ORDER BY TotalSpend DESC LIMIT 100
    """, conn)
    conn.close()

    # Friction Data from Neo4j
    driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "password123"))
    with driver.session() as session:
        result = session.run("""
            MATCH (c:Customer)-[:RAISED_TICKET]->(t)
            RETURN c.id as CustomerID, count(t) as TicketCount
        """)
        graph_df = pd.DataFrame([record.data() for record in result])
    driver.close()

    sql_df['CustomerID'] = sql_df['CustomerID'].astype(str)
    graph_df['CustomerID'] = graph_df['CustomerID'].astype(str)
    
    return pd.merge(sql_df, graph_df, on="CustomerID", how="inner")

# --- 4. UI LAYOUT ---
risk_df = get_risk_data()
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("The Risk Radar")
    st.write("Customers in the **Top Right** are high-value and high-friction.")
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.scatterplot(data=risk_df, x="TotalSpend", y="TicketCount", size="TotalSpend", sizes=(20, 500), ax=ax, color="red")
    for i in range(min(5, len(risk_df))):
        ax.text(risk_df.TotalSpend[i], risk_df.TicketCount[i], risk_df.CustomerID[i])
    st.pyplot(fig)

with col2:
    st.subheader("Critical Action List")
    st.dataframe(risk_df.sort_values(by="TicketCount", ascending=False), use_container_width=True)

# --- 5. AGENT UI ---
st.divider()
st.subheader("🔍 Ask the Analyst Agent")

if analyst_agent is None:
    st.warning("Agent is currently offline.")
else:
    user_q = st.text_input("Enter your business question:", key="unique_agent_input")

    if user_q:
        with st.spinner("Agent is thinking..."):
            inputs = {"question": user_q}
            final_state = analyst_agent.invoke(inputs)
            
            # Extract the report
            report_text = final_state.get("final_report") or final_state.get("final_answer")
            
            # Display Result
            st.chat_message("assistant").write(report_text)
            
            # --- NEW: DOWNLOAD BUTTON ---
            # This allows the user to save the findings as a .txt file
            st.download_button(
                label="📥 Download Report",
                data=report_text,
                file_name=f"churn_report_{user_q[:15]}.txt",
                mime="text/plain"
            )
            
            with st.expander("View Agent Reasoning (Trace)"):
                st.write(f"**Route Selected:** {final_state.get('selected_tool') or final_state.get('decision')}")
                st.code(f"**Query Generated:**\n{final_state.get('generated_query') or 'N/A'}")
                st.write(f"**Raw Data Retrieved:** {final_state.get('data_output') or final_state.get('data_payload')}")