import pandas as pd
from sqlalchemy import create_engine
from datetime import timedelta
import os

# Paths
RAW_DATA_PATH = "../data/online_retail_II.xlsx"
DB_PATH = "../data/churn_investigator.db"

def run_revenue_etl():
    print("🚀 Loading raw data (this might take a minute)...")
    # The dataset has two sheets (Year 2009-2010 and Year 2010-2011)
    df_1 = pd.read_excel(RAW_DATA_PATH, sheet_name="Year 2009-2010")
    df_2 = pd.read_excel(RAW_DATA_PATH, sheet_name="Year 2010-2011")
    df = pd.concat([df_1, df_2])

    print(f"📊 Initial Rows: {len(df)}")

    # 1. Filter: Western Europe Focus
    target_countries = ['United Kingdom', 'Germany', 'France', 'EIRE']
    df = df[df['Country'].isin(target_countries)]

    # 2. Cleaning: Remove null Customer IDs
    df = df.dropna(subset=['Customer ID'])

    # 3. Time-Shift: Add 12 Years to modernize 2009-2011 to 2021-2023
    print("⏰ Shifting timestamps by +12 years...")
    df['InvoiceDate'] = df['InvoiceDate'] + pd.offsets.DateOffset(years=12)

    # 4. Load to SQL (SQLite)
    print(f"💾 Loading {len(df)} cleaned rows into SQLite...")
    engine = create_engine(f"sqlite:///{DB_PATH}")
    
    # Standardizing column names for SQL best practices
    df.columns = [c.replace(' ', '') for c in df.columns]
    
    df.to_sql('transactions', con=engine, if_exists='replace', index=False)
    print("✅ ETL Revenue Silo Complete!")

if __name__ == "__main__":
    run_revenue_etl()