import pandas as pd
import joblib
from ortools.sat.python import cp_model

# ==========================================
# 1. قراءة البيانات والمودل
# ==========================================
DATA_DIR = "mock_data"
MODEL_DIR = "models"

print("⚙️ جاري قراءة البيانات ومودل الذكاء الاصطناعي...")
workers_df = pd.read_csv(f"{DATA_DIR}/workers.csv")
biometrics_df = pd.read_csv(f"{DATA_DIR}/wesad_biometrics.csv")
ops_df = pd.read_csv(f"{DATA_DIR}/sap_afvc_operations.csv")

# تجهيز أحدث قراءة إرهاق
latest_biometrics = biometrics_df.sort_values('Timestamp').groupby('Worker_ID').tail(1)
workers_data = pd.merge(workers_df, latest_biometrics[['Worker_ID', 'IoT_Fatigue_Index']], on='Worker_ID', how='left')

# تحميل المودل
ai_model = joblib.load(f"{MODEL_DIR}/tawazun_risk_model.pkl")
le = joblib.load(f"{MODEL_DIR}/label_encoder.pkl")
ops_df['Risk_Category_Encoded'] = le.transform(ops_df['Risk_Category'])

# ==========================================
# 2. بناء التوقعات المسبقة (Risk Matrix)
# ==========================================
# بنخلي الذكاء الاصطناعي يتوقع الخطر لكل (عامل + مهمة) قبل ما نجدولهم
risk_matrix = {}
for _, w in workers_data.iterrows():
    for _, t in ops_df.iterrows():
        # نفس الميزات اللي تدرب عليها المودل
        features = pd.DataFrame([{
            'Fatigue_Index': w['IoT_Fatigue_Index'],
            'Cumulative_Hours': w['Cumulative_Hours_Week'],
            'Cert_Confined_Days': w['ERP_Cert_Confined_Space_Days'],
            'Cert_Hot_Days': w['ERP_Cert_Hot_Work_Days'],
            'Task_Duration': t['Estimated_Duration_Hrs'],
            'Risk_Category_Encoded': t['Risk_Category_Encoded']
        }])
        risk_pred = ai_model.predict(features)[0]
        risk_matrix[(w['Worker_ID'], t['Op_ID'])] = risk_pred

# ==========================================
# 3. بناء محرك الجدولة (Google OR-Tools)
# ==========================================
print("🧠 جاري تشغيل محرك القيود والجدولة...")
model = cp_model.CpModel()
assign = {}

# المتغيرات: هل العامل سيقوم بالمهمة؟ (1 = نعم، 0 = لا)
for w in workers_data['Worker_ID']:
    for t in ops_df['Op_ID']:
        assign[(w, t)] = model.NewBoolVar(f'assign_{w}_{t}')

# قيد 1: كل مهمة تتنفذ بواسطة عامل واحد فقط (إذا أمكن جدولتها)
for t in ops_df['Op_ID']:
    model.AddAtMostOne(assign[(w, t)] for w in workers_data['Worker_ID'])

# قيد 2: دمج الذكاء الاصطناعي (يمنع إسناد مهمة لعامل إذا الخطر = 2 أي كارثي)
for w in workers_data['Worker_ID']:
    for t in ops_df['Op_ID']:
        if risk_matrix[(w, t)] == 2:
            model.Add(assign[(w, t)] == 0)

# قيد 3: إدارة تعارضات (SIMOPS)
# اكتشاف المهام في نفس المنطقة ومنع دمج (Hot_Work) مع (Chemical)
zones = ops_df['SIMOPS_Zone_ID'].unique()
for zone in zones:
    tasks_in_zone = ops_df[ops_df['SIMOPS_Zone_ID'] == zone]
    hot_tasks = tasks_in_zone[tasks_in_zone['Risk_Category'] == 'Hot_Work']['Op_ID'].tolist()
    chem_tasks = tasks_in_zone[tasks_in_zone['Risk_Category'] == 'Chemical']['Op_ID'].tolist()
    
    if hot_tasks and chem_tasks:
        for ht in hot_tasks:
            for ct in chem_tasks:
                # لا يمكن جدولة المهمتين في نفس الوقت
                ht_assigned = sum(assign[(w, ht)] for w in workers_data['Worker_ID'])
                ct_assigned = sum(assign[(w, ct)] for w in workers_data['Worker_ID'])
                model.Add(ht_assigned + ct_assigned <= 1)

# الهدف: جدولة أكبر عدد ممكن من المهام الآمنة
model.Maximize(sum(assign[(w, t)] for w in workers_data['Worker_ID'] for t in ops_df['Op_ID']))

# ==========================================
# 4. حل المشكلة وطباعة الجدول
# ==========================================
solver = cp_model.CpSolver()
status = solver.Solve(model)

if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
    print("\n✅ تم إنتاج الجدول الآمن بنجاح!")
    scheduled_tasks = 0
    for t in ops_df['Op_ID']:
        for w in workers_data['Worker_ID']:
            if solver.Value(assign[(w, t)]) == 1:
                scheduled_tasks += 1
                risk = risk_matrix[(w, t)]
                risk_text = "آمن 🟢" if risk == 0 else "تحذير 🟡"
                print(f"تم إسناد المهمة {t} للعامل {w} | حالة الخطر: {risk_text}")
    print(f"\nإجمالي المهام المجدولة: {scheduled_tasks} من أصل {len(ops_df)}")
else:
    print("❌ لم يتمكن المحرك من إيجاد جدول آمن!")