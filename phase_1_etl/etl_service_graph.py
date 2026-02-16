import pandas as pd
from sqlalchemy import create_engine
from neo4j import GraphDatabase

# Config
SQL_DB_PATH = "../data/churn_investigator.db"
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PW = "password123"

def setup_indexes(driver):
    """Creates indexes to make ingestion fast."""
    with driver.session() as session:
        print("⚡ Creating Neo4j indexes for speed...")
        session.run("CREATE INDEX customer_id_idx IF NOT EXISTS FOR (c:Customer) ON (c.id)")
        session.run("CREATE INDEX product_code_idx IF NOT EXISTS FOR (p:Product) ON (p.code)")

def run_graph_etl():
    engine = create_engine(f"sqlite:///{SQL_DB_PATH}")
    
    # Load and filter for Cancellations (start with 'C')
    print("📖 Reading cancellations from SQLite...")
    df = pd.read_sql("SELECT * FROM transactions WHERE Invoice LIKE 'C%'", con=engine)
    
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PW))
    setup_indexes(driver)
    
    with driver.session() as session:
        print(f"🛠️ Building Graph from {len(df)} cancellations...")
        
        # Batching improves performance further
        for i, row in df.iterrows():
            # Logic-based 'Reason' assignment
            reason = "General Return"
            desc = str(row['Description']).lower()
            if "glass" in desc: reason = "Broken on arrival"
            elif "shirt" in desc or "dress" in desc: reason = "Wrong Size"
            elif "metal" in desc: reason = "Surface Scratches"

            query = """
            MERGE (c:Customer {id: $cust_id})
            MERGE (p:Product {code: $stock_code})
            ON CREATE SET p.desc = $desc
            
            CREATE (t:SupportTicket {id: $inv_no, reason: $reason, date: $date})
            MERGE (c)-[:RAISED_TICKET]->(t)
            MERGE (t)-[:LINKED_TO]->(p)
            MERGE (c)-[:RETURNED_ITEM {date: $date}]->(p)
            """
            session.run(query, 
                cust_id=str(row['CustomerID']), 
                stock_code=str(row['StockCode']),
                desc=row['Description'],
                inv_no=str(row['Invoice']),
                reason=reason,
                date=str(row['InvoiceDate'])
            )
            
            if i % 1000 == 0:
                print(f"✅ Processed {i} rows...")
    
    driver.close()
    print("🏁 Phase 1 Complete: Graph is ready!")

if __name__ == "__main__":
    run_graph_etl()