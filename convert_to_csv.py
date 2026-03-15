"""
Converts stock_market_data.xlsx into individual CSV files for Tableau.
Run this after pipeline.py generates the Excel file.
"""
import pandas as pd
import os

os.makedirs('csv_data', exist_ok=True)
xlsx = pd.ExcelFile('stock_market_data.xlsx')

for sheet in xlsx.sheet_names:
    df = pd.read_excel(xlsx, sheet_name=sheet)
    path = f'csv_data/{sheet}.csv'
    df.to_csv(path, index=False)
    print(f'{sheet}.csv  →  {len(df):,} rows')

print('\nDone. Replace your old CSVs with the files in csv_data/ folder.')
