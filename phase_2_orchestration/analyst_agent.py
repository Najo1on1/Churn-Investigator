import os
import re
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, END
from typing import TypedDict
from tools import query_sql_revenue, query_neo4j_service

# Initialize local LLM
llm = ChatOllama(model="llama3", temperature=0)

def normalize_customer_id(text):
    """Finds 5-digit IDs and ensures they end in .0 for database matching."""
    # Look for any 5-digit number that doesn't already have a decimal
    return re.sub(r'\b(\d{5})\b(?!\.\d)', r'\1.0', text)

class AgentState(TypedDict):
    question: str
    selected_tool: str  # Matches your update
    generated_query: str
    data_payload: str
    final_answer: str

def router_node(state: AgentState):
    print("--- 🗺️ ROUTING QUESTION ---")
    prompt = f"""
    You are a professional Data Router.
    Question: {state['question']}

    RULES:
    1. Use 'SQL' ONLY for: Revenue, Sales totals, Country-specific counts, or transaction numbers.
    2. Use 'GRAPH' ONLY for: Support tickets, Return reasons, "Why" questions, and customer-product relationships.
    
    If the question mentions 'returns', 'tickets', or 'reasons', you MUST use GRAPH.
    Answer with only one word: SQL or GRAPH.
    """
    response = llm.invoke(prompt)
    return {"selected_tool": response.content.strip().upper()}

def engineer_node(state: AgentState):
    # 1. NORMALIZE THE ID FIRST
    normalized_question = normalize_customer_id(state['question'])
    
    print(f"--- ⚙️ GENERATING {state['selected_tool']} QUERY ---")
    
    sql_schema = "Table 'transactions' (Invoice, StockCode, Description, Quantity, InvoiceDate, Price, CustomerID, Country)."
    # Strictly define the verified relationships from your discovery notebook
    graph_schema = """
    Nodes: (c:Customer {id}), (p:Product {code, desc}), (t:SupportTicket {id, reason, date})
    Relationships: 
    (c)-[:RAISED_TICKET]->(t)
    (t)-[:LINKED_TO]->(p)
    (c)-[:RETURNED_ITEM]->(p)
    """

    negative_constraint = "STRICT RULE: Output ONLY the raw query string. No conversational text. No subqueries inside WHERE."

    if "SQL" in state['selected_tool']:
        prompt = f"""
        {negative_constraint}
        Write SQLite for: {normalized_question}
        Schema: {sql_schema}
        Note: CustomerID is a FLOAT (e.g. 17511.0). Use 'transactions' table only.
        """
    else:
        prompt = f"""
        {negative_constraint}
        Write Cypher for: {normalized_question}
        Schema: {graph_schema}
        
        STRICT RULES FOR CYPHER:
        1. To find return reasons, use: MATCH (t:SupportTicket) RETURN t.reason, count(t) AS freq ORDER BY freq DESC LIMIT 3
        2. To find why a specific customer filed tickets, use: MATCH (c:Customer {{id: '17511.0'}})-[:RAISED_TICKET]->(t:SupportTicket) RETURN t.reason, count(t) AS freq
        3. To find threats from return trends, use: MATCH (c:Customer)-[:RETURNED_ITEM]->(p:Product)<-[:LINKED_TO]-(t:SupportTicket) RETURN t.reason, count(t) AS freq ORDER BY freq DESC LIMIT 5
        """
    
    raw_response = llm.invoke(prompt).content.strip()
    
    # Cleaning the response
    query = raw_response.replace('```sql', '').replace('```cypher', '').replace('```', '').strip()
    if "SELECT" in query.upper() or "MATCH" in query.upper():
        start_idx = max(query.upper().find("SELECT"), query.upper().find("MATCH"))
        query = query[start_idx:]

    return {"generated_query": query}

def executor_node(state: AgentState):
    print(f"--- 🚀 EXECUTING QUERY: {state['generated_query']} ---")
    if "SQL" in state['selected_tool']:
        data = query_sql_revenue(state['generated_query'])
    else:
        data = query_neo4j_service(state['generated_query'])
    return {"data_payload": str(data)}

def reporter_node(state: AgentState):
    print("--- 🧠 FINAL ANALYSIS ---")
    report_prompt = f"""
    User asked: {state['question']}
    The database returned this exact data: {state['data_payload']}
    
    Task: Provide a concise, professional answer to the user's question. 
    STRICT RULES:
    1. Do NOT include phrases like 'Based on the provided data' or 'Here is a summary'.
    2. Do NOT add meta-commentary about how clear or straightforward the result is.
    3. If the data is a single number, just state the result clearly (e.g., 'The total revenue is $X').
    4. Provide ONLY the facts.
    """
    response = llm.invoke(report_prompt)
    return {"final_answer": response.content.strip()}

# Construct the LangGraph
builder = StateGraph(AgentState)

builder.add_node("router", router_node)
builder.add_node("engineer", engineer_node)
builder.add_node("executor", executor_node)
builder.add_node("reporter", reporter_node)

builder.set_entry_point("router")
builder.add_edge("router", "engineer")
builder.add_edge("engineer", "executor")
builder.add_edge("executor", "reporter")
builder.add_edge("reporter", END)

graph = builder.compile()

# Test with your France revenue question
test_input = {"question": "What is the total revenue from France?"}
for event in graph.stream(test_input):
    print(event)