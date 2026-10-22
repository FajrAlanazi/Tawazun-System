import pandas as pd
import numpy as np
import lightgbm as lgb
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report
import joblib
import os

# ==========================================
# 1. قراءة البيانات اللي ولدناها بالمرحلة الأولى
# ==========================================
DATA_DIR = "mock_data"
MODEL_DIR = "models"

if not os.path.exists(MODEL_DIR):
    os.makedirs(MODEL_DIR)

print("⚙️ جاري قراءة البيانات...")
workers_df = pd.read_csv(f"{DATA_DIR}/workers.csv")
biometrics_df = pd.read_csv(f"{DATA_DIR}/wesad_biometrics.csv")
ops_df = pd.read_csv(f"{DATA_DIR}/sap_afvc_operations.csv")

# ناخذ أحدث قراءة إرهاق لكل عامل
latest_biometrics = biometrics_df.sort_values('Timestamp').groupby('Worker_ID').tail(1)
workers_data = pd.merge(workers_df, latest_biometrics[['Worker_ID', 'IoT_Fatigue_Index']], on='Worker_ID', how='left')

# ==========================================
# 2. بناء بيانات التدريب (محاكاة دمج العمال مع المهام)
# ==========================================
# بنسوي جدول يدمج العمال مع المهام بشكل عشوائي عشان نعلم المودل وش الصح ووش الغلط
training_data = []

for _, worker in workers_data.iterrows():
    for _, op in ops_df.sample(n=3, random_state=2026).iterrows(): # نربط كل عامل بـ 3 مهام عشوائية للتدريب
        
        # هندسة الميزات (Feature Engineering)
        fatigue = worker['IoT_Fatigue_Index']
        hours = worker['Cumulative_Hours_Week']
        cert_confined = worker['ERP_Cert_Confined_Space_Days']
        cert_hot = worker['ERP_Cert_Hot_Work_Days']
        task_duration = op['Estimated_Duration_Hrs']
        risk_cat = op['Risk_Category']
        
        # وضع القواعد المنطقية اللي بيتعلم منها المودل (Safety Constraints)
        # 0 = Safe, 1 = Warning, 2 = Critical
        risk_level = 0 
        
        # قواعد الإرهاق وساعات العمل (API RP 755)
        if hours + task_duration > 92 or fatigue > 85:
            risk_level = 2
        elif hours + task_duration > 80 or fatigue > 70:
            risk_level = 1
            
        # قواعد الرخص (إذا المهمة تحتاج رخصة ورخصة العامل منتهية = خطر)
        if risk_cat == 'Confined_Space' and cert_confined < 0:
            risk_level = 2
        if risk_cat == 'Hot_Work' and cert_hot < 0:
            risk_level = 2
            
        training_data.append({
            'Worker_ID': worker['Worker_ID'],
            'Op_ID': op['Op_ID'],
            'Fatigue_Index': fatigue,
            'Cumulative_Hours': hours,
            'Cert_Confined_Days': cert_confined,
            'Cert_Hot_Days': cert_hot,
            'Task_Duration': task_duration,
            'Risk_Category': risk_cat,
            'Target_Risk_Level': risk_level
        })

train_df = pd.DataFrame(training_data)

# ==========================================
# 3. تجهيز المودل (LightGBM)
# ==========================================
print("🧠 جاري تدريب مودل توازن (LightGBM)...")

# تحويل النصوص لأرقام عشان يفهمها المودل
le = LabelEncoder()
train_df['Risk_Category_Encoded'] = le.fit_transform(train_df['Risk_Category'])

# تحديد المدخلات (الميزات) والمخرجات (الهدف)
X = train_df[['Fatigue_Index', 'Cumulative_Hours', 'Cert_Confined_Days', 'Cert_Hot_Days', 'Task_Duration', 'Risk_Category_Encoded']]
y = train_df['Target_Risk_Level']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=2026)

# إعداد وتدريب المودل
model = lgb.LGBMClassifier(n_estimators=100, learning_rate=0.1, random_state=2026, verbose=-1)
model.fit(X_train, y_train)

# ==========================================
# 4. التقييم والحفظ
# ==========================================
y_pred = model.predict(X_test)
print("\n📊 نتائج دقة المودل:")
print(classification_report(y_test, y_pred, target_names=['Safe', 'Warning', 'Critical']))

# حفظ المودل ومحول النصوص
joblib.dump(model, f"{MODEL_DIR}/tawazun_risk_model.pkl")
joblib.dump(le, f"{MODEL_DIR}/label_encoder.pkl")
print(f"✅ تم حفظ المودل بنجاح في مجلد {MODEL_DIR}/")