# Tawazun | Automated SIMOPS & Safety Center

**Tawazun** is an Enterprise-Grade Process Safety Management (PSM) and AI Resource Allocation system designed for high-risk industrial environments (Petrochemicals & Mining). 

By integrating Operations Research (OR) and Machine Learning (ML), Tawazun actively monitors worker fatigue via IoT biometrics and automates task scheduling to prevent catastrophic Simultaneous Operations (SIMOPS) conflicts and API RP 755 violations.

**Note:** A full video demonstration of the dashboard interface and the automated scheduling engine in action is available on my **LinkedIn profile**.

## Key Features
- **AI-Driven Fatigue Tracking:** Uses simulated IoT biometric data (HRV, EDA) to evaluate cognitive and physiological fatigue in real-time.
- **Automated Constraint Resolution:** Instantly reassigns critical/fatigued workers from hazardous tasks to safe personnel using constraint logic.
- **SIMOPS Conflict Prevention:** Prevents spatially and chemically conflicting tasks (e.g., Hot Work near Chemical leakage zones) from being scheduled simultaneously.
- **Enterprise Clean Dashboard:** Built with Streamlit and Plotly for a highly responsive, dark-mode command center interface, including dynamic Gantt charts and audit logs.

## Tech Stack
- **Backend & Data:** Python, Pandas
- **Machine Learning:** LightGBM, Scikit-Learn
- **Optimization Engine:** OR-Tools / Timefold principles
- **Frontend / UI:** Streamlit, Plotly

## How to Run Locally
1. Clone this repository.
2. Install dependencies:
   `pip install -r requirements.txt`
3. Generate the Mock Data (SAP ERP & WESAD IoT Simulation):
   `python phase1_mock_data.py`
4. Launch the Command Center Dashboard:
   `python -m streamlit run phase5_dashboard.py`

---

# نظام توازن | مركز التحكم الآلي للعمليات المتزامنة والسلامة

**توازن** هو نظام مؤسسي متقدم لإدارة سلامة العمليات (PSM) وتخصيص الموارد بالذكاء الاصطناعي، مصمم خصيصاً لبيئات العمل شديدة الخطورة (مثل قطاعات البتروكيماويات والتعدين).

من خلال دمج بحوث العمليات (OR) وتعلم الآلة (ML)، يقوم "توازن" بمراقبة إرهاق العمال بشكل استباقي عبر مستشعرات إنترنت الأشياء (IoT Biometrics)، ويقوم بأتمتة جدولة المهام لمنع التعارضات الكارثية للعمليات المتزامنة (SIMOPS) وتجاوزات معايير السلامة مثل (API RP 755).

**ملاحظة:** يتوفر فيديو عرض توضيحي كامل لواجهة التحكم ومحرك الجدولة الآلية أثناء عمله في حسابي على **لينكد إن (LinkedIn)**.

## الميزات الرئيسية
- **تتبع الإرهاق بالذكاء الاصطناعي:** يستخدم بيانات حيوية محاكية لمستشعرات IoT لتقييم الإجهاد الفسيولوجي في الوقت الفعلي.
- **حل القيود آلياً:** يقوم بإعادة توجيه العمال المرهقين أو المعرضين للخطر من المهام الخطرة إلى كوادر آمنة فورياً وبشكل تلقائي.
- **منع تعارضات SIMOPS:** يمنع جدولة المهام المتعارضة مكانياً وكيميائياً في نفس الوقت.
- **لوحة تحكم مؤسسية احترافية:** مبنية باستخدام Streamlit و Plotly لتوفير واجهة تحكم داكنة وسريعة الاستجابة، تتضمن جداول زمنية تفاعلية وسجلات تدقيق.

## التقنيات المستخدمة
- **البيانات والخلفية البرمجية:** Python, Pandas
- **تعلم الآلة (AI):** LightGBM, Scikit-Learn
- **محرك التحسين والجدولة:** مبادئ OR-Tools / Timefold
- **الواجهة الأمامية:** Streamlit, Plotly

## طريقة التشغيل محلياً
1. قم باستنساخ المستودع (Clone).
2. تثبيت المكتبات المطلوبة:
   `pip install -r requirements.txt`
3. توليد البيانات الوهمية:
   `python phase1_mock_data.py`
4. تشغيل لوحة التحكم (الداشبورد):
   `python -m streamlit run phase5_dashboard.py`

---

## License & Copyright
Copyright © 2026 Fajr Atif Al-Anazi. All Rights Reserved.
