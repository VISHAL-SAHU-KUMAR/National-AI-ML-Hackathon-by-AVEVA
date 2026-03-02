import pandas as pd
paths = [
    r"b:\Users\VIshal Sahu\Downloads\National AIML Hackathon by AVEVA\_h_batch_process_data.xlsx",
    r"b:\Users\VIshal Sahu\Downloads\National AIML Hackathon by AVEVA\_h_batch_production_data.xlsx",
]
for p in paths:
    try:
        df = pd.read_excel(p)
        print("FILE", p)
        print("COLUMNS", list(df.columns))
        print("ROWS", len(df))
    except Exception as e:
        print("ERROR", p, str(e))
