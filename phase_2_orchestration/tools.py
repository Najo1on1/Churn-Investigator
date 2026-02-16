import sqlite3
from neo4j import GraphDatabase

# --- TOOL 1: SQL ACCOUNTANT ---
def query_sql_revenue(query: str):
    """Use this tool to get financial data, transaction counts, and churn lists."""
    conn = sqlite3.connect("../data/churn_investigator.db")
    cursor = conn.cursor()
    try:
        cursor.execute(query)
        res = cursor.fetchall()
        return str(res)
    except Exception as e:
        return f"SQL Error: {e}"
    finally:
        conn.close()

# --- TOOL 2: GRAPH INVESTIGATOR ---
def query_neo4j_service(cypher_query: str):
    """Use this tool to find 'Why' customers are unhappy using graph relationships."""
    driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "password123"))
    with driver.session() as session:
        try:
            result = session.run(cypher_query)
            return [record.data() for record in result]
        except Exception as e:
            return f"Graph Error: {e}"
        finally:
            driver.close()