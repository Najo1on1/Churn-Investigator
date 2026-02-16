# 🔍 Churn Investigator: Enterprise Risk Radar

An advanced industrial-grade analytics platform that bridges the gap between **Structured Relational Data** (Revenue/Sales) and **Unstructured Graph Intelligence** (Service Friction/Support Tickets). This system uses an **Agentic LangGraph Workflow** to route natural language questions to the appropriate data silo, providing actionable insights into customer churn.

## 🚀 Key Features

* **Hybrid RAG Architecture**: Orchestrates queries across **SQLite** (1M+ rows) and **Neo4j** (Graph Logic) [cite: 2026-02-05].
* **Risk Radar Visualization**: A real-time Streamlit dashboard that maps customer spend against support ticket frequency to identify high-risk accounts.
* **Agentic Routing**: Uses **LangGraph** and **Ollama (LLaVA/Llama 3)** to dynamically generate SQL and Cypher queries based on user intent [cite: 2026-02-05].
* **Cognitive Data Normalization**: Custom logic to handle floating-point ID mismatches and schema hallucinations during AI code generation.
* **Professional Reporting**: Generates concise, executive-level summaries with a built-in report export feature.

---

## 🛠️ Tech Stack

* **Language**: Python 3.10+ [cite: 2026-02-05]
* **AI Orchestration**: LangGraph, LangChain [cite: 2026-02-05]
* **LLM**: Ollama (Llama 3) running locally on **NVIDIA RTX 4060 Ti** [cite: 2026-02-04, 2026-02-10]
* **Databases**: SQLite (Relational), Neo4j (Graph) [cite: 2026-02-05]
* **Frontend**: Streamlit [cite: 2026-02-05]
* **Environment**: Ubuntu WSL [cite: 2026-02-10]

---

## 🏗️ System Architecture

The project is structured into isolated micro-pipelines to ensure scalability and maintainability:

1. **Phase 1: ETL & Infra**: Data ingestion from `online_retail_II.xlsx` into SQL and Neo4j.
2. **Phase 2: Orchestration**: The LangGraph "Brain" which includes:
* `Router Node`: Determines if a question is about Revenue (SQL) or Service (Graph).
* `Engineer Node`: Generates schema-accurate code.
* `Executor Node`: Interacts with the local databases.


3. **Phase 3: Watchtower (HUD)**: The Streamlit interface for business users.

---

## 📈 Data Insights & Schema

### **Database Schema**

* **SQL (transactions)**: `Invoice`, `StockCode`, `Quantity`, `Price`, `CustomerID` (Float), `Country`.
* **Neo4j (Graph)**:
* Nodes: `(Customer)`, `(Product)`, `(SupportTicket)`.
* Relationships: `[:RAISED_TICKET]`, `[:LINKED_TO]`, `[:RETURNED_ITEM]`.



### **The Risk Radar Logic**

The system identifies risk by looking at the **Top-Right Quadrant**:

* **High Spend**: High revenue impact if lost.
* **High Friction**: High number of support tickets indicating dissatisfaction.
* *Example*: Customer `14911.0` (Spend: £270k | Tickets: 366) represents a critical churn threat.

---

## 🔧 Installation & Setup

1. **Clone the Repository**:
```bash
git clone https://github.com/Najo1on1/Eco-Sentry-Integrated-Edge-AI-Security-Pipeline.git

```


2. **Start Infrastructure**:
```bash
cd phase_1_etl/infra && docker-compose up -d

```


3. **Launch Dashboard**:
```bash
cd phase_3_dashboard && source venv_hud/bin/activate
streamlit run dashboard.py

```



---

## 🧠 Engineering Challenges Solved

* **The Hallucination Problem**: Prevented the LLM from inventing a `customers` table by injecting strict negative constraints into the system prompt.
* **Type Normalization**: Solved a "No Results Found" bug by implementing a regex-based ID cleaner that ensures 5-digit IDs match the floating-point format used in the source data.
* **Cypher Syntax Discipline**: Optimized graph queries by providing few-shot examples, preventing the agent from using SQL-style `GROUP BY` logic in Neo4j.

---