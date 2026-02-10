import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import time

# 1. KONFIGURASI HALAMAN
st.set_page_config(page_title="Dashboard Productivity 2026", layout="wide")

# 2. CSS INJECTION (SUPPORT LIGHT & DARK MODE + CUSTOM MODERN LOADER)
st.markdown("""
    <style>
    :root {
        --bg-color: #F0F2F6;
        --card-bg: #FFFFFF;
        --text-color: #262730;
        --border-color: #E0E0E0;
        --metric-val: #1f77b4;
        --accent-color: #1f77b4;
    }
    @media (prefers-color-scheme: dark) {
        :root {
            --bg-color: #0E1117;
            --card-bg: #262730;
            --text-color: #FAFAFA;
            --border-color: #4B4B4B;
            --metric-val: #60B4FF;
            --accent-color: #60B4FF;
        }
    }
    .stApp { background-color: var(--bg-color); }
    
    /* Modern Metric Card */
    div[data-testid="metric-container"] {
        background-color: var(--card-bg) !important;
        border: 2px solid var(--border-color) !important;
        padding: 20px !important;
        border-radius: 12px !important;
        box-shadow: 0px 4px 12px rgba(0,0,0,0.1) !important;
        transition: transform 0.3s ease;
    }
    div[data-testid="metric-container"]:hover {
        transform: translateY(-5px);
    }
    
    [data-testid="stMetricValue"] { color: var(--metric-val) !important; font-weight: 700 !important; }
    .stExpander { background-color: var(--card-bg) !important; border: 1px solid var(--border-color) !important; border-radius: 12px !important; }
    h1, h2, h3 { color: var(--text-color) !important; font-family: 'Inter', sans-serif; font-weight: 700; }
    hr { border-top: 2px solid var(--border-color) !important; }

    /* CUSTOM MODERN LOADER CSS */
    .loader-container {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 40px;
    }
    .loader {
        width: 50px;
        height: 50px;
        border: 5px solid var(--border-color);
        border-top: 5px solid var(--accent-color);
        border-radius: 50%;
        animation: spin 1s linear infinite;
        box-shadow: 0 0 15px var(--accent-color);
    }
    @keyframes spin {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    .loader-text {
        margin-top: 20px;
        font-weight: 600;
        color: var(--accent-color);
        letter-spacing: 1px;
    }
    </style>
    """, unsafe_allow_html=True)

# --- FUNGSI CLEANING ---
def load_and_clean_data(file_obj, is_csv=True):
    if is_csv:
        df = pd.read_csv(file_obj, low_memory=False)
    else:
        df = pd.read_excel(file_obj, engine='openpyxl')
    
    df.columns = df.columns.str.replace("\n", " ", regex=False).str.replace(r"\s+", " ", regex=True).str.strip()
    df = df.loc[:, ~df.columns.str.contains("^Unnamed")]
    return df

def remove_duplicate_columns(df):
    cols = pd.Series(df.columns)
    for dup in cols[cols.duplicated()].unique():
        cols[cols[cols == dup].index.values.tolist()] = [f"{dup}_{i}" if i != 0 else dup for i in range(sum(cols == dup))]
    df.columns = cols
    return df

def get_final_data(file_obj, is_csv=True):
    df = load_and_clean_data(file_obj, is_csv)
    df = remove_duplicate_columns(df)
    column_map = {
        'Code Uniq 3': 'PO_Line', 'Project Code': 'Project Code', 'Status PO': 'Status PO',
        'Operator': 'Operator', 'RPM': 'RPM', 'Work Category': 'Work Category',
        'PO Value (Revenue Value)': 'PO Value', 'Total Invoiced': 'Invoice',
        'Years & Month Produktivity Team (REV)': 'Month_REV'
    }
    actual_cols = df.columns.tolist()
    final_mapping = {}
    for target_key, simple_name in column_map.items():
        match = [c for c in actual_cols if target_key.replace('u', '').lower() in c.replace('u', '').lower()]
        if match: final_mapping[match[0]] = simple_name
    df_filtered = df[list(final_mapping.keys())].copy()
    df_filtered.rename(columns=final_mapping, inplace=True)
    for col in ['PO Value', 'Invoice']:
        if col in df_filtered.columns:
            df_filtered[col] = df_filtered[col].astype(str).str.replace(',', '', regex=False).str.replace('"', '', regex=False).str.strip()
            df_filtered[col] = pd.to_numeric(df_filtered[col], errors='coerce').fillna(0)
    return df_filtered

# --- UI START ---
st.markdown("<h1 style='text-align: center;'>🚀 Productivity Monitoring Dashboard</h1>", unsafe_allow_html=True)

# TOMBOL DIPISAH
col_up1, col_up2 = st.columns(2)
uploaded_csv = col_up1.file_uploader("📂 Upload Database (CSV)", type=["csv"], key="csv_uploader")
uploaded_excel = col_up2.file_uploader("📊 Upload Database (Excel)", type=["xlsx", "xls"], key="excel_uploader")

uploaded_file = None
is_csv_flag = True

if uploaded_csv:
    uploaded_file = uploaded_csv
    is_csv_flag = True
elif uploaded_excel:
    uploaded_file = uploaded_excel
    is_csv_flag = False

if uploaded_file is not None:
    # ISU: CUSTOM LOADER ANIMATION
    placeholder = st.empty()
    with placeholder.container():
        st.markdown("""
            <div class="loader-container">
                <div class="loader"></div>
                <div class="loader-text">MENYIAPKAN DATA ...</div>
            </div>
        """, unsafe_allow_html=True)
        
        # Simulasi sedikit delay biar animasinya kelihatan (opsional, bisa diapus kalo datanya udah berat beneran)
        time.sleep(1)
        df_raw = get_final_data(uploaded_file, is_csv=is_csv_flag)
    
    # Bersihin loader setelah beres
    placeholder.empty()

    try:
        # --- FILTERS ---
        st.markdown("### 🔍 Filter Controls")
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            project_list = sorted(df_raw['Project Code'].dropna().unique().tolist())
            selected_projects = st.multiselect("Pilih Project Code:", ["ALL"] + project_list, default=["ALL"])
        with col_f2:
            month_list = sorted(df_raw['Month_REV'].dropna().unique().tolist(), reverse=True)
            selected_months = st.multiselect("Pilih Bulan (REV):", ["ALL"] + month_list, default=["ALL"])

        # LOGIKA FILTER
        df_display = df_raw.copy()
        if "ALL" not in selected_projects:
            df_display = df_display[df_display['Project Code'].isin(selected_projects)]
        if "ALL" not in selected_months:
            df_display = df_display[df_display['Month_REV'].isin(selected_months)]

        # --- INPUT TARGET ---
        with st.expander("🎯 Set Target RPM", expanded=False):
            t_col = st.columns(4)
            t_barly = t_col[0].number_input("Barly D", value=1355000000)
            t_ade_k = t_col[1].number_input("Ade Kris", value=1200000000)
            t_ade_s = t_col[2].number_input("Ade Suwandi", value=2500000000)
            t_amin = t_col[3].number_input("Amin Jaelani", value=1100000000)
        
        RPM_TARGET_MAP = {"Barly D": t_barly, "Ade Kris": t_ade_k, "Ade Suwandi": t_ade_s, "Amin Jaelani": t_amin}

        st.divider()

        # --- SUMMARY METRICS (DINAMIS) ---
        st.markdown("### 📊 Summary Statistics")
        m_col = st.columns(3)
        m_col[0].metric("Total PO Value", f"IDR {df_display['PO Value'].sum():,.0f}")
        m_col[1].metric("Total Invoiced", f"IDR {df_display['Invoice'].sum():,.0f}")
        m_col[2].metric("Total Projects (Uniq)", f"{df_display['PO_Line'].nunique():,}")

        st.divider()

        # --- CHART 1: PERFORMANCE ---
        st.subheader("Chart 1: Performance Achievement & Operator Analysis")
        df_agg = df_display.groupby('RPM')['PO Value'].sum().reset_index()
        df_agg['Target'] = df_agg['RPM'].map(RPM_TARGET_MAP)
        df_agg = df_agg[df_agg['Target'].notna()].copy()
        df_agg['Percentage (%)'] = df_agg.apply(lambda x: (x['PO Value'] / x['Target'] * 100) if x['Target'] != 0 else 0, axis=1).round(2)
        df_op_count = df_display[df_display['RPM'].isin(RPM_TARGET_MAP.keys())].groupby('RPM').size().reset_index(name='Op_Count')
        df_agg = df_agg.merge(df_op_count, on='RPM', how='left').fillna(0)

        c1a, c1b = st.columns([1.5, 1])
        with c1a:
            fig1 = make_subplots(specs=[[{"secondary_y": True}]])
            fig1.add_trace(go.Bar(x=df_agg['RPM'], y=df_agg['PO Value'], name='Actual', marker_color='#1f77b4', offsetgroup=1), secondary_y=False)
            fig1.add_trace(go.Bar(x=df_agg['RPM'], y=df_agg['Target'], name='Target', marker_color='#9BAABB', offsetgroup=2), secondary_y=False)
            fig1.add_trace(go.Bar(x=df_agg['RPM'], y=df_agg['Op_Count'], name='Project Count', marker_color='#FF9F43', offsetgroup=3), secondary_y=True)
            fig1.update_layout(barmode='group', height=400, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig1, use_container_width=True)
        with c1b:
            df_op_dist = df_display[df_display['RPM'].isin(RPM_TARGET_MAP.keys())].groupby('Operator').size().reset_index(name='Total')
            fig_op = px.pie(df_op_dist, values='Total', names='Operator', hole=0.4, title="Operator Dist.")
            fig_op.update_layout(paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_op, use_container_width=True)

        st.divider()

        # --- CHART 2: ACHIEVEMENT & GAP ---
        st.subheader("Chart 2: Filtered Achievement & Gap Details")
        c2a, c2b = st.columns([1, 1.2])
        with c2a:
            total_act = df_agg['PO Value'].sum()
            total_tar = df_agg['Target'].sum()
            fig2 = px.pie(names=["Actual", "Remaining"], values=[total_act, max(0, total_tar-total_act)], hole=0.4, color_discrete_sequence=['#1f77b4', '#EF5350'])
            fig2.update_layout(paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig2, use_container_width=True)
        with c2b:
            st.write("**RPM Gap Analysis (Sisa Target):**")
            df_gap = df_agg.copy()
            df_gap['Remaining Amount'] = df_gap['Target'] - df_gap['PO Value']
            df_gap['Gap (%)'] = (100 - df_gap['Percentage (%)']).apply(lambda x: max(0, x))
            st.dataframe(df_gap[['RPM', 'PO Value', 'Target', 'Percentage (%)', 'Gap (%)', 'Remaining Amount']].style.format({
                'PO Value': '{:,.0f}', 'Target': '{:,.0f}', 'Percentage (%)': '{:.2f}%', 'Gap (%)': '{:.2f}%', 'Remaining Amount': '{:,.0f}'
            }), use_container_width=True)

        st.divider()

        # --- CHART 3: WORK CATEGORY ---
        st.subheader("Chart 3: Work Category Analysis")
        c3a, c3b = st.columns([1.2, 0.8])
        df_cat = df_display.groupby(['RPM', 'Work Category']).size().reset_index(name='Count')
        with c3a:
            fig3_bar = px.bar(df_cat, x='RPM', y='Count', color='Work Category', barmode='stack', text_auto=True, title="Category per RPM")
            fig3_bar.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig3_bar, use_container_width=True)
        with c3b:
            df_cat_t = df_display.groupby('Work Category').size().reset_index(name='Total')
            fig3_pie = px.pie(df_cat_t, values='Total', names='Work Category', hole=0.4, title="Overall Category Split")
            fig3_pie.update_layout(paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig3_pie, use_container_width=True)
        
        if not df_cat.empty:
            st.dataframe(df_cat.pivot(index='RPM', columns='Work Category', values='Count').fillna(0).astype(int), use_container_width=True)

        st.divider()

        # --- CHART 4: STATUS PO ---
        st.subheader("Chart 4: Status PO Analysis")
        c4a, c4b = st.columns([1.2, 0.8])
        df_status = df_display.groupby(['RPM', 'Status PO']).size().reset_index(name='Count')
        with c4a:
            fig4_bar = px.bar(df_status, x='RPM', y='Count', color='Status PO', barmode='group', text_auto=True)
            fig4_bar.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig4_bar, use_container_width=True)
        with c4b:
            df_stat_t = df_display.groupby('Status PO').size().reset_index(name='Total')
            fig4_pie = px.pie(df_stat_t, values='Total', names='Status PO', hole=0.4)
            fig4_pie.update_layout(paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig4_pie, use_container_width=True)
        
        if not df_status.empty:
            st.dataframe(df_status.pivot(index='RPM', columns='Status PO', values='Count').fillna(0).astype(int), use_container_width=True)

    except Exception as e:
        st.error(f"Error: {e}")
else:
    st.info("☝️ Upload salah satu file!!")