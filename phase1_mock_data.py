import pandas as pd
import numpy as np
from faker import Faker
import random
from datetime import datetime, timedelta
import os

# ==========================================
# إعدادات النظام وتجهيز بيئة العمل (PM / Software Engineer)
# ==========================================
fake = Faker()
Faker.seed(2026)
np.random.seed(2026)
random.seed(2026)

DATA_DIR = "mock_data"
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

NUM_WORKERS = 100
NUM_ORDERS = 50
SIMOPS_ZONES = [f"ZONE_{i}" for i in range(1, 11)]

# ==========================================
# 1. توليد بيانات العمال (ERP Worker Profiles)
# ==========================================
def generate_workers():
    workers = []
    for i in range(1, NUM_WORKERS + 1):
        worker = {
            "Worker_ID": f"W_{i:03d}",
            "Name": fake.name(),
            "Cumulative_Hours_Week": round(random.uniform(30, 60), 1), # ساعات العمل التراكمية
            "ERP_Cert_Confined_Space_Days": random.randint(-10, 365), # بالسالب يعني منتهية
            "ERP_Cert_Hot_Work_Days": random.randint(-5, 365),
            "ERP_Cert_LOTO_Days": random.randint(10, 365)
        }
        workers.append(worker)
    
    # حقن حالة شاذة (Safety Engineer Injection):
    # عامل تجاوز حد 92 ساعة الأسبوعي (API RP 755) لاختبار النظام لاحقاً
    workers[0]["Cumulative_Hours_Week"] = 95.5 
    workers[0]["ERP_Cert_Confined_Space_Days"] = -2 # رخصة منتهية
    
    df = pd.DataFrame(workers)
    df.to_csv(f"{DATA_DIR}/workers.csv", index=False)
    return df

# ==========================================
# 2. توليد بيانات المستشعرات الحيوية (WESAD IoT Data)
# ==========================================
def generate_wesad_iot_data(workers_df):
    iot_records = []
    base_time = datetime.now().replace(minute=0, second=0, microsecond=0)
    
    for worker_id in workers_df["Worker_ID"]:
        # توليد 5 قراءات متسلسلة لكل عامل لمحاكاة تدفق TimescaleDB
        for min_offset in range(0, 50, 10): 
            timestamp = base_time + timedelta(minutes=min_offset)
            
            # HRV: تقلب معدل ضربات القلب (انخفاضه يعني إرهاق)
            hrv = round(random.uniform(20.0, 80.0), 2)
            # EDA: النشاط الكهربائي للجلد (ارتفاعه يعني توتر/إرهاق)
            eda = round(random.uniform(0.1, 5.0), 3)
            
            # حساب مؤشر الإرهاق الفعلي (IoT_Fatigue_Index) من 0 إلى 100
            fatigue_index = int(100 - hrv + (eda * 10))
            fatigue_index = max(0, min(100, fatigue_index)) # حصر القيمة بين 0 و 100
            
            iot_records.append({
                "Timestamp": timestamp.isoformat(),
                "Worker_ID": worker_id,
                "HRV_ms": hrv,
                "EDA_uS": eda,
                "IoT_Fatigue_Index": fatigue_index
            })
            
    df = pd.DataFrame(iot_records)
    df.to_csv(f"{DATA_DIR}/wesad_biometrics.csv", index=False)
    return df

# ==========================================
# 3. محاكاة نظام إدارة الصيانة (SAP PM - Orders & Operations)
# ==========================================
def generate_sap_pm_data():
    # جدول AUFK: ترويسة أوامر الصيانة
    orders = []
    base_date = datetime.now().date()
    
    for i in range(1, NUM_ORDERS + 1):
        orders.append({
            "Order_ID": f"ORD_{i:04d}",
            "Order_Type": random.choice(["PM01", "PM02", "PM03"]), # صيانة دورية، طارئة، إلخ
            "Planned_Date": (base_date + timedelta(days=random.randint(0, 3))).isoformat(),
            "Priority": random.choice(["High", "Medium", "Low"])
        })
    pd.DataFrame(orders).to_csv(f"{DATA_DIR}/sap_aufk_orders.csv", index=False)
    
    # جدول AFVC: تفاصيل العمليات والـ SIMOPS
    operations = []
    risk_cats = ["Mechanical", "Hot_Work", "Chemical", "Electrical"]
    
    for order in orders:
        num_ops = random.randint(1, 3)
        for op_idx in range(1, num_ops + 1):
            operations.append({
                "Op_ID": f"{order['Order_ID']}_{op_idx:02d}",
                "Order_ID": order['Order_ID'],
                "SIMOPS_Zone_ID": random.choice(SIMOPS_ZONES),
                "Equipment_Status": random.choice(["Active", "Out_of_Service", "Isolated"]),
                "Risk_Category": random.choice(risk_cats),
                "Secondary_Risk_Category": random.choice([None, "Confined_Space", "High_Pressure"]),
                "Estimated_Duration_Hrs": round(random.uniform(2.0, 8.0), 1)
            })
            
    # حقن حالات شاذة هندسية (Logic Interlocks & SIMOPS Conflicts):
    # 1. تعارض SIMOPS (لحام + مواد كيميائية في نفس النطاق)
    operations[0]["SIMOPS_Zone_ID"] = "ZONE_CRITICAL"
    operations[0]["Risk_Category"] = "Hot_Work"
    operations[1]["SIMOPS_Zone_ID"] = "ZONE_CRITICAL"
    operations[1]["Risk_Category"] = "Chemical"
    
    # 2. قيد العزل (Piper Alpha Case) - معدة معزولة ومطلوب تشغيلها
    operations[2]["Equipment_Status"] = "Out_of_Service"
    operations[2]["Risk_Category"] = "Start_Up"
    
    df_ops = pd.DataFrame(operations)
    df_ops.to_csv(f"{DATA_DIR}/sap_afvc_operations.csv", index=False)
    return df_ops

# ==========================================
# 4. محاكاة تصاريح العمل (SAP IHPA)
# ==========================================
def generate_sap_ihpa_permits(workers_df, ops_df):
    permits = []
    active_workers = workers_df["Worker_ID"].tolist()
    
    for index, op in ops_df.iterrows():
        assigned_worker = random.choice(active_workers)
        permits.append({
            "Permit_ID": f"PRM_{op['Op_ID']}",
            "Op_ID": op['Op_ID'],
            "Worker_ID": assigned_worker,
            "Permit_Status": "Pending_Approval",
            "Required_Cert": op['Risk_Category']
        })
        
    df = pd.DataFrame(permits)
    df.to_csv(f"{DATA_DIR}/sap_ihpa_permits.csv", index=False)
    print("✅ تم بنجاح توليد بيانات نظام 'توازن' في مجلد mock_data/")

# تنفيذ دورة توليد البيانات
if __name__ == "__main__":
    print("⚙️ جاري بناء البيئة الوهمية لنظام توازن...")
    df_workers = generate_workers()
    generate_wesad_iot_data(df_workers)
    df_ops = generate_sap_pm_data()
    generate_sap_ihpa_permits(df_workers, df_ops)