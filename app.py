import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import time
import numpy as np

# 1. KONFIGURASI HALAMAN
st.set_page_config(page_title="Dashboard Productivity 2026", layout="wide")

# 2. CSS INJECTION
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
        'Years & Month Produktivity Team (REV)': 'Month_REV', 'Region': 'Region'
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

col_up1, col_up2 = st.columns(2)
uploaded_csv = col_up1.file_uploader("📂 Upload Database (CSV)", type=["csv"])
uploaded_excel = col_up2.file_uploader("📊 Upload Database (Excel)", type=["xlsx", "xls"])

uploaded_file = None
is_csv_flag = True

if uploaded_csv:
    uploaded_file = uploaded_csv
    is_csv_flag = True
elif uploaded_excel:
    uploaded_file = uploaded_excel
    is_csv_flag = False

if uploaded_file is not None:
    placeholder = st.empty()
    with placeholder.container():
        st.markdown("""
            <div class="loader-container">
                <div class="loader"></div>
                <div class="loader-text">MENYIAPKAN DATA ...</div>
            </div>
        """, unsafe_allow_html=True)
    time.sleep(1)
    df_raw = get_final_data(uploaded_file, is_csv=is_csv_flag)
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

        df_display = df_raw.copy()
        if "ALL" not in selected_projects:
            df_display = df_display[df_display['Project Code'].isin(selected_projects)]
        if "ALL" not in selected_months:
            df_display = df_display[df_display['Month_REV'].isin(selected_months)]

        # --- INPUT TARGET ---
        with st.expander("🎯 Set Target RPM (PO Value)", expanded=False):
            t_col = st.columns(4)
            t_barly = t_col[0].number_input("Barly D", value=1355000000)
            t_ade_k = t_col[1].number_input("Ade Kris", value=1200000000)
            t_ade_s = t_col[2].number_input("Ade Suwandi", value=2500000000)
            t_amin = t_col[3].number_input("Amin Jaelani", value=1100000000)
        
        RPM_TARGET_MAP = {"Barly D": t_barly, "Ade Kris": t_ade_k, "Ade Suwandi": t_ade_s, "Amin Jaelani": t_amin}

        # --- AUTO-GENERATE INVOICE TARGET (dari PO Value bulan SEBELUMNYA sesuai filter) ---
        def generate_invoice_target_from_po(df_source, df_all):
            """
            Generate invoice target untuk setiap RPM dari PO Value bulan SEBELUMNYA
            Contoh: Jika filter bulan 2026-01, ambil PO Value dari 2025-12 sebagai invoice target
            """
            from dateutil.relativedelta import relativedelta
            
            invoice_target = {}
            
            # Ambil Month_REV yang tersedia di df_source (data yang sudah di-filter)
            available_months = df_source['Month_REV'].unique()
            
            if len(available_months) == 0:
                return RPM_TARGET_MAP
            
            for rpm in RPM_TARGET_MAP.keys():
                try:
                    # Untuk setiap month yang di-filter, ambil PO Value dari bulan sebelumnya
                    total_po_prev_month = 0
                    
                    for month_str in available_months:
                        # Parse month yang di-filter dan kurangi 1 bulan
                        current_month = pd.to_datetime(month_str, format='%Y-%m')
                        prev_month = current_month - relativedelta(months=1)
                        prev_month_str = prev_month.strftime('%Y-%m')
                        
                        # Cari data di df_all dengan RPM dan Month_REV = bulan sebelumnya
                        prev_data = df_all[(df_all['RPM'] == rpm) & (df_all['Month_REV'] == prev_month_str)]
                        if len(prev_data) > 0:
                            total_po_prev_month += prev_data['PO Value'].sum()
                    
                    if total_po_prev_month > 0:
                        invoice_target[rpm] = total_po_prev_month
                except:
                    pass
            
            return invoice_target if invoice_target else RPM_TARGET_MAP
        
        INVOICE_TARGET_MAP = generate_invoice_target_from_po(df_display, df_raw)

        st.divider()

        # --- SUMMARY METRICS ---
        st.markdown("### 📊 Summary Statistics")
        m_col = st.columns(3)
        m_col[0].metric("Total PO Value", f"IDR {df_display['PO Value'].sum():,.0f}")
        m_col[1].metric("Total Invoiced", f"IDR {df_display['Invoice'].sum():,.0f}")
        m_col[2].metric("Total Projects (Uniq)", f"{df_display['PO_Line'].nunique():,}")

        st.divider()

        # --- GABUNGAN CHART 1 & CHART 2 (SIDE-BY-SIDE) ---
        st.subheader("📊 Performance Overview (Capture Mode)")
        
        c_left, c_right = st.columns([1.1, 1])

        with c_left:
            st.markdown("##### RPM Achievement vs Target")
            df_agg = df_display.groupby('RPM')['PO Value'].sum().reset_index()
            df_agg['Target'] = df_agg['RPM'].map(RPM_TARGET_MAP)
            df_agg = df_agg[df_agg['Target'].notna()].copy()
            df_agg['Percentage (%)'] = df_agg.apply(lambda x: (x['PO Value'] / x['Target'] * 100) if x['Target'] != 0 else 0, axis=1).round(2)
            df_op_count = df_display[df_display['RPM'].isin(RPM_TARGET_MAP.keys())].groupby('RPM').size().reset_index(name='Op_Count')
            df_agg = df_agg.merge(df_op_count, on='RPM', how='left').fillna(0)

            fig1 = make_subplots(specs=[[{"secondary_y": True}]])
            
            # ACHIEVEMENT BAR + ANGKA (FORMAT M)
            fig1.add_trace(go.Bar(
                x=df_agg['RPM'], y=df_agg['PO Value'], name='Achievement', marker_color='#1f77b4', offsetgroup=1,
                text=df_agg['PO Value'].apply(lambda x: f"{x/1_000_000_000:.2f}M"),
                textposition='auto',
                textfont=dict(size=10)
            ), secondary_y=False)
            
            # TARGET BAR + ANGKA (FORMAT M)
            fig1.add_trace(go.Bar(
                x=df_agg['RPM'], y=df_agg['Target'], name='Target Achievement', marker_color='#9BAABB', offsetgroup=2,
                text=df_agg['Target'].apply(lambda x: f"{x/1_000_000_000:.1f}M"),
                textposition='auto',
                textfont=dict(size=10)
            ), secondary_y=False)
            
            # PROJECTS BAR
            fig1.add_trace(go.Bar(
                x=df_agg['RPM'], y=df_agg['Op_Count'], name='Projects', marker_color='#FF9F43', offsetgroup=3,
                text=df_agg['Op_Count'], textposition='auto'
            ), secondary_y=True)
            
            fig1.update_layout(
                barmode='group', height=450, margin=dict(l=10, r=10, t=10, b=10),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)'
            )
            st.plotly_chart(fig1, use_container_width=True)

        with c_right:
            st.markdown("##### Total & Gap Details")
            total_act = df_agg['PO Value'].sum()
            total_tar = df_agg['Target'].sum()
            perc_total = (total_act / total_tar * 100) if total_tar != 0 else 0
            
            # FORMAT TICK GAUGE KE M (Miliar)
            tick_vals = np.linspace(0, 100, 11)
            tick_text = [f"{(v/100 * total_tar / 1_000_000_000):.1f}M" for v in tick_vals]

            fig_gauge = go.Figure(go.Indicator(
                mode = "gauge+number",
                value = perc_total,
                domain = {'x': [0, 1], 'y': [0.1, 0.85]}, 
                number = {'suffix': "%", 'font': {'size': 60, 'color': 'var(--text-color)', 'family': 'Arial Black'}},
                title = {'text': "TOTAL PERFORMANCE", 'font': {'size': 18}},
                gauge = {
                    'axis': {'range': [None, 100], 'tickvals': tick_vals, 'ticktext': tick_text, 'tickfont': {'size': 11}},
                    'bar': {'color': "#1f77b4", 'thickness': 0.5},
                    'steps': [
                        {'range': [0, 50], 'color': 'rgba(255, 75, 75, 0.4)'}, 
                        {'range': [50, 80], 'color': 'rgba(255, 187, 51, 0.4)'}, 
                        {'range': [80, 100], 'color': 'rgba(0, 200, 81, 0.4)'}
                    ],
                    'threshold': {'line': {'color': "var(--text-color)", 'width': 4}, 'value': perc_total}
                }
            ))
            fig_gauge.update_layout(height=320, margin=dict(l=40, r=40, t=80, b=20), paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_gauge, use_container_width=True)

            # TABEL DETAIL (FORMAT IDR BIAR TETAP LENGKAP)
            df_gap = df_agg.copy()
            df_gap['Remaining Amount'] = df_gap['Target'] - df_gap['PO Value']
            df_gap['Gap (%)'] = (100 - df_gap['Percentage (%)']).apply(lambda x: max(0, x))
            
            # Rename columns untuk display
            df_gap_display = df_gap[['RPM', 'Target', 'PO Value', 'Percentage (%)', 'Gap (%)', 'Remaining Amount']].copy()
            df_gap_display.columns = ['RPM', 'Target', 'Total Achievement', 'Percentage (%)', 'Gap (%)', 'Remaining Amount']
            
            st.dataframe(df_gap_display.style.format({
                'Target': '{:,.0f}', 'Total Achievement': '{:,.0f}', 'Percentage (%)': '{:.2f}%', 'Gap (%)': '{:.2f}%', 'Remaining Amount': '{:,.0f}'
            }), use_container_width=True)

        st.divider()

        # --- DUPLIKASI CHART UNTUK INVOICE VS TARGET ---
        st.subheader("📊 Invoice Performance Overview")
        
        c_left2, c_right2 = st.columns([1.1, 1])

        with c_left2:
            st.markdown("##### RPM Invoice vs Target")
            df_inv = df_display.groupby('RPM')['Invoice'].sum().reset_index()
            df_inv['Target'] = df_inv['RPM'].map(INVOICE_TARGET_MAP)
            df_inv = df_inv[df_inv['Target'].notna()].copy()
            df_inv['Percentage (%)'] = df_inv.apply(lambda x: (x['Invoice'] / x['Target'] * 100) if x['Target'] != 0 else 0, axis=1).round(2)
            df_inv_count = df_display[df_display['RPM'].isin(INVOICE_TARGET_MAP.keys())].groupby('RPM').size().reset_index(name='Op_Count')
            df_inv = df_inv.merge(df_inv_count, on='RPM', how='left').fillna(0)

            fig_inv1 = make_subplots(specs=[[{"secondary_y": True}]])
            
            # INVOICE BAR + ANGKA (FORMAT M)
            fig_inv1.add_trace(go.Bar(
                x=df_inv['RPM'], y=df_inv['Invoice'], name='Invoice', marker_color='#00C853', offsetgroup=1,
                text=df_inv['Invoice'].apply(lambda x: f"{x/1_000_000_000:.2f}M"),
                textposition='auto',
                textfont=dict(size=10)
            ), secondary_y=False)
            
            # TARGET BAR + ANGKA (FORMAT M)
            fig_inv1.add_trace(go.Bar(
                x=df_inv['RPM'], y=df_inv['Target'], name='Target Invoice', marker_color='#9BAABB', offsetgroup=2,
                text=df_inv['Target'].apply(lambda x: f"{x/1_000_000_000:.1f}M"),
                textposition='auto',
                textfont=dict(size=10)
            ), secondary_y=False)
            
            # PROJECTS BAR
            fig_inv1.add_trace(go.Bar(
                x=df_inv['RPM'], y=df_inv['Op_Count'], name='Projects', marker_color='#FF9F43', offsetgroup=3,
                text=df_inv['Op_Count'], textposition='auto'
            ), secondary_y=True)
            
            fig_inv1.update_layout(
                barmode='group', height=450, margin=dict(l=10, r=10, t=10, b=10),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)'
            )
            st.plotly_chart(fig_inv1, use_container_width=True)

        with c_right2:
            st.markdown("##### Total Invoice & Gap Details")
            total_inv = df_inv['Invoice'].sum()
            total_tar_inv = df_inv['Target'].sum()
            perc_total_inv = (total_inv / total_tar_inv * 100) if total_tar_inv != 0 else 0
            
            # FORMAT TICK GAUGE KE M (Miliar)
            tick_vals_inv = np.linspace(0, 100, 11)
            tick_text_inv = [f"{(v/100 * total_tar_inv / 1_000_000_000):.1f}M" for v in tick_vals_inv]

            fig_gauge_inv = go.Figure(go.Indicator(
                mode = "gauge+number",
                value = perc_total_inv,
                domain = {'x': [0, 1], 'y': [0.1, 0.85]}, 
                number = {'suffix': "%", 'font': {'size': 60, 'color': 'var(--text-color)', 'family': 'Arial Black'}},
                title = {'text': "TOTAL INVOICE", 'font': {'size': 18}},
                gauge = {
                    'axis': {'range': [None, 100], 'tickvals': tick_vals_inv, 'ticktext': tick_text_inv, 'tickfont': {'size': 11}},
                    'bar': {'color': "#00C853", 'thickness': 0.5},
                    'steps': [
                        {'range': [0, 50], 'color': 'rgba(255, 75, 75, 0.4)'}, 
                        {'range': [50, 80], 'color': 'rgba(255, 187, 51, 0.4)'}, 
                        {'range': [80, 100], 'color': 'rgba(0, 200, 81, 0.4)'}
                    ],
                    'threshold': {'line': {'color': "var(--text-color)", 'width': 4}, 'value': perc_total_inv}
                }
            ))
            fig_gauge_inv.update_layout(height=320, margin=dict(l=40, r=40, t=80, b=20), paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_gauge_inv, use_container_width=True)

            # TABEL DETAIL INVOICE
            df_inv_gap = df_inv.copy()
            df_inv_gap['Remaining Amount'] = df_inv_gap['Target'] - df_inv_gap['Invoice']
            df_inv_gap['Gap (%)'] = (100 - df_inv_gap['Percentage (%)']).apply(lambda x: max(0, x))
            
            # Rename columns untuk display
            df_inv_gap_display = df_inv_gap[['RPM', 'Target', 'Invoice', 'Percentage (%)', 'Gap (%)', 'Remaining Amount']].copy()
            df_inv_gap_display.columns = ['RPM', 'Target', 'Total Invoice', 'Percentage (%)', 'Gap (%)', 'Remaining Amount']
            
            st.dataframe(df_inv_gap_display.style.format({
                'Target': '{:,.0f}', 'Total Invoice': '{:,.0f}', 'Percentage (%)': '{:.2f}%', 'Gap (%)': '{:.2f}%', 'Remaining Amount': '{:,.0f}'
            }), use_container_width=True)

        st.divider()
        c3, c4 = st.columns(2)
        with c3:
            st.subheader("Chart 3: Operator Distribution")
            df_cat = df_display.groupby('Operator').size().reset_index(name='Total')
            fig3 = px.pie(df_cat, values='Total', names='Operator', hole=0.4)
            fig3.update_traces(
                textinfo='value+percent', # Nampilin angka asli & persentase
                texttemplate='%{value} <br>(%{percent})', # Format: Angka (Persen)
                textfont_size=12
            )
            fig3.update_layout(height=350, paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig3, use_container_width=True)

        with c4:
            st.subheader("Chart 4: Status PO Distribution")
            df_stat = df_display.groupby('Status PO').size().reset_index(name='Total')
            fig4 = px.pie(df_stat, values='Total', names='Status PO', hole=0.4)
            fig4.update_layout(height=350, paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig4, use_container_width=True)

    except Exception as e:
        st.error(f"Error: {e}")
else:
    st.info("☝️ Upload salah satu file untuk memulai!")
