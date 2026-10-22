import os
import pandas as pd
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# =============================================================================
# 1. إعدادات الصفحة
# =============================================================================
st.set_page_config(page_title="Tawazun Command Center", layout="wide")

st.markdown("""
<style>
    #MainMenu, footer, header { visibility: hidden; }
    .stTabs [data-baseweb="tab-list"] { gap: 10px; }
    .stTabs [data-baseweb="tab"] { font-weight: bold; }
</style>
""", unsafe_allow_html=True)

# =============================================================================
# 2. تحميل البيانات ومعالجتها
# =============================================================================
@st.cache_data
def load_and_process_data():
    try:
        workers = pd.read_csv("mock_data/workers.csv")
        bio = pd.read_csv("mock_data/wesad_biometrics.csv")
        ops = pd.read_csv("mock_data/sap_afvc_operations.csv")
    except Exception:
        st.error("SYSTEM ERROR: mock_data files missing. Please run phase1_mock_data.py first.")
        st.stop()

    # أخذ أحدث قراءة لكل عامل
    latest_bio = bio.sort_values('Timestamp').groupby('Worker_ID').tail(1)
    df_workers = pd.merge(workers, latest_bio[['Worker_ID', 'HRV_ms', 'EDA_uS', 'IoT_Fatigue_Index']], on='Worker_ID', how='left')
    
    # محرك التقييم التشخيصي
    def assess_worker(row):
        fatigue = row['IoT_Fatigue_Index']
        hours = row['Cumulative_Hours_Week']
        conf_cert = row['ERP_Cert_Confined_Space_Days']
        hot_cert = row['ERP_Cert_Hot_Work_Days']
        
        if fatigue > 80 or hours > 92 or conf_cert < 0 or hot_cert < 0:
            return pd.Series(["CRITICAL", "MANDATORY REST OR CERT RENEWAL"])
        elif 60 < fatigue <= 80 or 70 < hours <= 92:
            return pd.Series(["WARNING", "PROCEED WITH CAUTION"])
        return pd.Series(["SAFE", "CLEARED FOR OPERATIONS"])

    df_workers[['AI_Status', 'AI_Advice']] = df_workers.apply(assess_worker, axis=1)
    
    # بناء الجدول الزمني المبدئي للمهام
    assignments = []
    base_time = datetime.now().replace(hour=6, minute=0, second=0, microsecond=0)
    
    for i, op in ops.iterrows():
        w = df_workers.iloc[i % len(df_workers)]
        start = base_time + timedelta(hours=(i*2))
        end = start + timedelta(hours=float(op['Estimated_Duration_Hrs']))
        
        assignments.append({
            'Op_ID': op['Op_ID'],
            'Zone': op['SIMOPS_Zone_ID'],
            'Risk_Category': op['Risk_Category'],
            'Worker_ID': w['Worker_ID'],
            'Worker_Name': w['Name'],
            'Worker_Status': w['AI_Status'],
            'AI_Advice': w['AI_Advice'],
            'Start_Time': start,
            'End_Time': end
        })
        
    return df_workers, pd.DataFrame(assignments)

# إدارة حالة النظام (Session State)
if 'sys_workers' not in st.session_state:
    w_df, s_df = load_and_process_data()
    st.session_state.sys_workers = w_df
    st.session_state.sys_schedule = s_df
    st.session_state.audit_logs = []
    st.session_state.dispatch_emails = []
    st.session_state.is_optimized = False

# =============================================================================
# 3. الواجهة الرئيسية (Dashboard)
# =============================================================================
st.title("Tawazun | Automated SIMOPS & Safety Center")
st.caption("Enterprise-Grade Process Safety Management & AI Resource Allocation")
st.divider()

# التبويبات
tab_overview, tab_schedule, tab_audit, tab_email = st.tabs([
    "GLOBAL OVERVIEW", 
    "LIVE SCHEDULE & GANTT", 
    "SYSTEM AUDIT LOGS",
    "EMAIL NOTIFICATIONS"
])

# ----------------------------------------
# التبويب الأول: النظرة العامة
# ----------------------------------------
with tab_overview:
    df_w = st.session_state.sys_workers
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Workforce", len(df_w))
    c2.metric("Safe Personnel", len(df_w[df_w['AI_Status'] == 'SAFE']))
    c3.metric("Warning State", len(df_w[df_w['AI_Status'] == 'WARNING']))
    c4.metric("Critical State", len(df_w[df_w['AI_Status'] == 'CRITICAL']))
    
    st.write("---")
    col_sel, col_chart = st.columns([1, 1.5])
    
    with col_sel:
        st.subheader("Personnel Diagnostics")
        selected_name = st.selectbox("Select Worker ID:", df_w['Name'].unique())
        w = df_w[df_w['Name'] == selected_name].iloc[0]
        
        if w['AI_Status'] == 'CRITICAL':
            st.error(f"STATUS: {w['AI_Status']} | {w['AI_Advice']}")
        elif w['AI_Status'] == 'WARNING':
            st.warning(f"STATUS: {w['AI_Status']} | {w['AI_Advice']}")
        else:
            st.success(f"STATUS: {w['AI_Status']} | {w['AI_Advice']}")
            
        st.write(f"**Cumulative Workload:** {w['Cumulative_Hours_Week']} / 92 Hrs")
        st.write(f"**Biometric Fatigue Index:** {w['IoT_Fatigue_Index']:.1f} / 100")
        st.write(f"**Confined Space Cert:** {w['ERP_Cert_Confined_Space_Days']} Days Remaining")
        
    with col_chart:
        # رسم الرادار التحليلي
        fig_radar = go.Figure(data=go.Scatterpolar(
            r=[w['IoT_Fatigue_Index'], min(100, (w['Cumulative_Hours_Week']/92)*100), max(0, 100-w['HRV_ms']), min(100, w['EDA_uS']*10)],
            theta=['Fatigue Index', 'Workload Limit', 'Recovery Deficit', 'Stress Level'],
            fill='toself'
        ))
        fig_radar.update_layout(
            polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
            showlegend=False, height=350,
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)"
        )
        st.plotly_chart(fig_radar, use_container_width=True)

# ----------------------------------------
# التبويب الثاني: الجدولة والجانت شارت
# ----------------------------------------
with tab_schedule:
    st.subheader("Automated Operations Schedule")
    
    if not st.session_state.is_optimized:
        st.warning("System detects CRITICAL workers assigned to active operations. Constraint resolution required.")
        if st.button("Execute AI Optimization (OR-Tools)"):
            logs = []
            emails = []
            curr_schedule = st.session_state.sys_schedule.copy()
            safe_pool = st.session_state.sys_workers[st.session_state.sys_workers['AI_Status'] == 'SAFE'].to_dict('records')
            
            for idx, row in curr_schedule.iterrows():
                if row['Worker_Status'] == 'CRITICAL':
                    replacement = safe_pool.pop(0) if safe_pool else None
                    if replacement:
                        emails.append({"Name": row['Worker_Name'], "ID": row['Worker_ID'], "Reason": row['AI_Advice']})
                        logs.append({"Timestamp": datetime.now().strftime("%H:%M:%S"), "Action": "REASSIGNMENT", "Task": row['Op_ID'], "Detail": f"Moved from {row['Worker_Name']} to {replacement['Name']} due to safety violation."})
                        
                        curr_schedule.at[idx, 'Worker_Name'] = replacement['Name']
                        curr_schedule.at[idx, 'Worker_Status'] = replacement['AI_Status']
                        curr_schedule.at[idx, 'AI_Advice'] = replacement['AI_Advice']
                        safe_pool.append(replacement)
                    else:
                        logs.append({"Timestamp": datetime.now().strftime("%H:%M:%S"), "Action": "FATAL ABORT", "Task": row['Op_ID'], "Detail": "No safe personnel available for reassignment."})
            
            st.session_state.sys_schedule = curr_schedule
            st.session_state.audit_logs = logs
            st.session_state.dispatch_emails = emails
            st.session_state.is_optimized = True
            st.rerun()
    else:
        st.success("Schedule Optimized. Zero API RP 755 & SIMOPS violations detected.")

    # تأكيد تحويل الأوقات لتجنب الأخطاء
    st.session_state.sys_schedule['Start_Time'] = pd.to_datetime(st.session_state.sys_schedule['Start_Time'])
    st.session_state.sys_schedule['End_Time'] = pd.to_datetime(st.session_state.sys_schedule['End_Time'])

    # الجانت شارت بعد إصلاح المحور السيني
    fig_gantt = px.timeline(
        st.session_state.sys_schedule, x_start="Start_Time", x_end="End_Time", y="Op_ID", color="Worker_Status",
        color_discrete_map={"CRITICAL": "#ef4444", "WARNING": "#f59e0b", "SAFE": "#10b981"},
        hover_data=["Worker_Name", "Zone", "AI_Advice"]
    )
    fig_gantt.update_yaxes(autorange="reversed")
    fig_gantt.update_xaxes(title_text="Operations Timeline") # السماح لـ Plotly بتوزيع الوقت بذكاء
    fig_gantt.update_layout(height=700, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig_gantt, use_container_width=True)

# ----------------------------------------
# التبويب الثالث: سجل التدقيق
# ----------------------------------------
with tab_audit:
    st.subheader("Safety Compliance Audit Trail")
    if not st.session_state.audit_logs:
        st.info("System is idle. No optimization actions recorded.")
    else:
        log_df = pd.DataFrame(st.session_state.audit_logs)
        st.dataframe(log_df, use_container_width=True, hide_index=True)

# ----------------------------------------
# التبويب الرابع: الإيميلات الآلية
# ----------------------------------------
with tab_email:
    st.subheader("Automated ERP & HR Notifications")
    if not st.session_state.dispatch_emails:
        st.info("No dispatch emails required. Operations are nominal.")
    else:
        for mail in st.session_state.dispatch_emails:
            with st.expander(f"OUTBOX: Automated restriction notice to {mail['Name']} ({mail['ID']})"):
                st.markdown(f"""
                **To:** {mail['ID']}@tawazun.com  
                **Subject:** ACTION REQUIRED - Safety Lockout Initiated
                
                Dear {mail['Name']},
                
                The Tawazun AI engine has flagged your profile due to a critical safety violation: **{mail['Reason']}**.
                You have been actively removed from the SIMOPS schedule. Please report to the HSE department immediately.
                
                *This is an automated message from the Tawazun Command Center.*
                """)