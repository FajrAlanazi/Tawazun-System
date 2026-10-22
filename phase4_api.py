from fastapi import FastAPI, HTTPException
import pandas as pd
import os

app = FastAPI(title="Tawazun Enterprise API", version="1.0.0")

DATA_DIR = "mock_data"

@app.get("/")
def health_check():
    return {"status": "Tawazun Backend is running"}

@app.get("/api/v1/workers/fatigue")
def get_realtime_fatigue():
    # Simulate fetching live IoT wearable data
    try:
        biometrics_df = pd.read_csv(f"{DATA_DIR}/wesad_biometrics.csv")
        latest_data = biometrics_df.sort_values('Timestamp').groupby('Worker_ID').tail(1)
        result = latest_data[['Worker_ID', 'IoT_Fatigue_Index', 'Timestamp']].to_dict(orient='records')
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Database connection error")

@app.get("/api/v1/operations/simops")
def get_simops_zones():
    # Simulate fetching active operations from SAP PM
    try:
        ops_df = pd.read_csv(f"{DATA_DIR}/sap_afvc_operations.csv")
        active_ops = ops_df[ops_df['Equipment_Status'] == 'Active']
        result = active_ops[['Op_ID', 'SIMOPS_Zone_ID', 'Risk_Category']].to_dict(orient='records')
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail="SAP Integration error")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)