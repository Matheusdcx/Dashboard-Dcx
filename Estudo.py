import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
import numpy as np
from datetime import datetime
from streamlit_autorefresh import st_autorefresh 

# 1. CONFIGURAÇÃO DA PÁGINA
st.set_page_config(page_title="Dashboard DCX - Clientes no Centro", layout="wide")

# --- NAVEGAÇÃO NO MENU LATERAL ---
if 'pagina' not in st.session_state:
    st.session_state.pagina = "Geral"

with st.sidebar:
    st.title("Menu de Navegação")
    if st.button("📊 Dashboard Geral", use_container_width=True):
        st.session_state.pagina = "Geral"
        st.rerun()
    if st.button("⚠️ Principais Falhas", use_container_width=True):
        st.session_state.pagina = "Falhas"
        st.rerun()
    st.markdown("---")
    st.caption("Versão 3.0 - DCX Embalagens")

# --- CONFIGURAÇÕES E DICIONÁRIOS DE METAS ---
home = os.path.expanduser("~")
caminho_excel = os.path.join(home, r"OneDrive - DCX EMBALAGENS\DCX - Compartilhado DCX\BI\python\reclamacoes_python.xlsx")

METAS_2026_GERAL = {
    "01-2026": 203, "02-2026": 172, "03-2026": 141,
    "04-2026": 110, "05-2026": 77, "06-2026": 46
}

METAS_CARREGAMENTO = {
    "04-2026": 37, "05-2026": 25, "06-2026": 15
}

def buscar_logo():
    formatos = ['logo.png', 'logo.jpg', 'logo.jpeg', 'logo.webp']
    for formato in formatos:
        if os.path.exists(formato): return formato
    return None

def carregar_dados():
    try:
        with open(caminho_excel, "rb") as f:
            df = pd.read_excel(f, sheet_name="dados")
        df["DATA"] = pd.to_datetime(df["DATA"], errors="coerce")
        df = df.dropna(subset=["DATA"])
        df["PONTUAÇÃO"] = pd.to_numeric(df["PONTUAÇÃO"], errors="coerce").fillna(0)
        df["ANO"] = df["DATA"].dt.year.astype(str)
        df["MES_ANO"] = df["DATA"].dt.strftime('%m-%Y') 
        def agrupar_tipos(tipo):
            if pd.isna(tipo) or str(tipo).strip() == "": return "REMOVER"
            tipo = str(tipo).strip().upper()
            if tipo in ['B', 'C', 'D', 'E', 'BCDE']: return "BCDE"
            return tipo
        df["TIPO_AGRUPADO"] = df["TIPO DE CLIENTE"].apply(agrupar_tipos)
        return df
    except:
        return pd.DataFrame()

df_atual = carregar_dados()

# --- PÁGINA 1: DASHBOARD GERAL ---
if st.session_state.pagina == "Geral":
    st_autorefresh(interval=30 * 1000, key="datarefresh_g")
    
    col_logo, col_tit, col_ano, col_mes = st.columns([0.6, 2.4, 1, 1])
    arquivo_logo = buscar_logo()
    with col_logo:
        if arquivo_logo: st.image(arquivo_logo, width=120)
    with col_tit:
        st.markdown('<div style="line-height: 1.1;"><h1 style="color:#004b8d; margin-bottom:0;">Clientes no Centro</h1><p style="color:#555; font-size:22px; font-weight:bold; margin-top:0;">BI de Reclamações</p></div>', unsafe_allow_html=True)

    lista_anos = sorted(df_atual["ANO"].unique(), reverse=True)
    ano_sel = col_ano.selectbox("Ano:", lista_anos, key="f_ano_g")
    df_ano = df_atual[df_atual["ANO"] == ano_sel]
    lista_meses = ["Todos"] + sorted(df_ano["MES_ANO"].unique().tolist())
    mes_sel = col_mes.selectbox("Mês:", lista_meses, key="f_mes_g")

    df_filtrado = df_atual[df_atual["ANO"] == ano_sel]
    if mes_sel != "Todos":
        df_filtrado = df_filtrado[df_filtrado["MES_ANO"] == mes_sel]

    st.caption(f"🕒 Sincronizado: {datetime.now().strftime('%H:%M:%S')}")

    m1, m2, m3, m4 = st.columns(4)
    pontos_total = int(df_filtrado["PONTUAÇÃO"].sum())
    qtd_dias = df_filtrado["DATA"].dt.date.nunique()
    media_diaria = round(pontos_total / qtd_dias, 1) if qtd_dias > 0 else 0

    st.markdown('<style>.metric-card { background-color: #f8f9fa; border-left: 5px solid #004b8d; padding: 10px; border-radius: 10px; text-align: center; }.metric-value { font-size: 28px; color: #004b8d; font-weight: 800; }</style>', unsafe_allow_html=True)
    m1.markdown(f'<div class="metric-card">Reclamações<br><span class="metric-value">{len(df_filtrado)}</span></div>', unsafe_allow_html=True)
    m2.markdown(f'<div class="metric-card">Pontuação Total<br><span class="metric-value">{pontos_total}</span></div>', unsafe_allow_html=True)
    m3.markdown(f'<div class="metric-card">Meta Período<br><span class="metric-value">{METAS_2026_GERAL.get(mes_sel, "-")}</span></div>', unsafe_allow_html=True)
    m4.markdown(f'<div class="metric-card">Média Diária<br><span class="metric-value">{media_diaria}</span></div>', unsafe_allow_html=True)

    st.subheader("Evolução Mensal vs Meta (%)")
    res_m = df_filtrado.groupby("MES_ANO", sort=False)["PONTUAÇÃO"].sum().reset_index()
    if not res_m.empty:
        l_f, l_s, l_c = [], [], []
        for m in res_m["MES_ANO"]:
            df_m = df_filtrado[df_filtrado["MES_ANO"] == m]
            if not df_m.empty:
                l_f.append(df_m.groupby("TIPO DE FALHAS")["PONTUAÇÃO"].sum().idxmax())
                l_s.append(df_m.groupby("SETOR CLASSIFICADO")["PONTUAÇÃO"].sum().idxmax())
                l_c.append(df_m[df_m["TIPO_AGRUPADO"] != "REMOVER"].groupby("TIPO_AGRUPADO")["PONTUAÇÃO"].sum().idxmax())
            else: l_f.append("-"); l_s.append("-"); l_c.append("-")
        res_m["TOP_F"], res_m["TOP_S"], res_m["TOP_C"] = l_f, l_s, l_c
        def calc_meta(row):
            meta = METAS_2026_GERAL.get(row["MES_ANO"], 0)
            var = ((row["PONTUAÇÃO"] / meta) - 1) * 100 if meta > 0 else 0
            cor = "#28A745" if meta > 0 and row["PONTUAÇÃO"] <= meta else "#FF4B4B"
            label = f"{int(row['PONTUAÇÃO'])} ({'+' if var > 0 else ''}{round(var, 1)}%)"
            return cor, label, meta, round(var, 1)
        res_m[['COR', 'LABEL', 'META_V', 'VAR']] = res_m.apply(lambda r: pd.Series(calc_meta(r)), axis=1)
        fig_m = go.Figure()
        fig_m.add_trace(go.Bar(x=res_m["MES_ANO"], y=res_m["PONTUAÇÃO"], text=res_m["LABEL"], textposition="outside", marker_color=res_m["COR"],
            hovertemplate="<b>Top Falha:</b> %{customdata[2]}<br><b>Top Setor:</b> %{customdata[3]}<br><b>Top Cliente:</b> %{customdata[4]}<extra></extra>",
            customdata=res_m[['META_V', 'VAR', 'TOP_F', 'TOP_S', 'TOP_C']], textfont=dict(size=18, weight="bold")))
        fig_m.add_trace(go.Scatter(x=res_m["MES_ANO"], y=res_m["META_V"], mode="lines+markers", line=dict(color="#555", dash="dash")))
        fig_m.update_layout(height=350, showlegend=False, yaxis=dict(visible=False, range=[0, res_m["PONTUAÇÃO"].max() * 1.6]))
        st.plotly_chart(fig_m, use_container_width=True)

    st.markdown("---")
    st.subheader("Top 10 Tipos de Falhas")
    df_f_graph = df_filtrado.groupby("TIPO DE FALHAS")["PONTUAÇÃO"].sum().reset_index().sort_values("PONTUAÇÃO", ascending=False).head(10)
    if not df_f_graph.empty:
        fig_f = go.Figure()
        fig_f.add_trace(go.Bar(x=df_f_graph["TIPO DE FALHAS"], y=df_f_graph["PONTUAÇÃO"], text=df_f_graph["PONTUAÇÃO"], textposition="outside", marker_color="#004b8d",
            textfont=dict(size=16, weight="bold"), cliponaxis=False))
        fig_f.update_layout(height=400, yaxis=dict(visible=False, range=[0, df_f_graph["PONTUAÇÃO"].max() * 1.4]), xaxis=dict(tickangle=-45), margin=dict(t=50))
        st.plotly_chart(fig_f, use_container_width=True)

    st.markdown("---")
    c1, c2 = st.columns(2)
    cores_rosca = ["#002147", "#003366", "#004b8d", "#0066cc", "#3399ff"]
    
    with c1:
        ds = df_filtrado.groupby("SETOR CLASSIFICADO")["PONTUAÇÃO"].sum().reset_index().sort_values("PONTUAÇÃO", ascending=False).head(5)
        fig_setor = px.pie(ds, values="PONTUAÇÃO", names="SETOR CLASSIFICADO", hole=0.5, title="Top 5 Setores", color_discrete_sequence=cores_rosca)
        # AJUSTE: Exibir Pontos e Porcentagem
        fig_setor.update_traces(textinfo='value+percent', texttemplate='%{value} pts<br>%{percent}')
        st.plotly_chart(fig_setor, use_container_width=True)
        
    with c2:
        do = df_filtrado[df_filtrado["TIPO_AGRUPADO"] != "REMOVER"].groupby("TIPO_AGRUPADO")["PONTUAÇÃO"].sum().reset_index()
        fig_categ = px.pie(do, values="PONTUAÇÃO", names="TIPO_AGRUPADO", hole=0.5, title="Categorias de Clientes", color_discrete_sequence=cores_rosca)
        # AJUSTE: Exibir Pontos e Porcentagem
        fig_categ.update_traces(textinfo='value+percent', texttemplate='%{value} pts<br>%{percent}')
        st.plotly_chart(fig_categ, use_container_width=True)

# --- PÁGINA 2: PRINCIPAIS FALHAS (CARREGAMENTO) ---
elif st.session_state.pagina == "Falhas":
    st_autorefresh(interval=30 * 1000, key="datarefresh_f")
    hoje = datetime.now()
    mes_atual_str = hoje.strftime('%m-%Y')
    meta_f = METAS_CARREGAMENTO.get(mes_atual_str, 37)
    limite_verde = meta_f * 0.8

    col_logo, col_tit = st.columns([0.6, 4.4])
    arquivo_logo = buscar_logo()
    with col_logo:
        if arquivo_logo: st.image(arquivo_logo, width=120)
    with col_tit:
        st.markdown(f'''<div style="line-height: 1.1;"><h1 style="color:#004b8d; margin-bottom:0;">Principais Falhas</h1>
        <p style="color:#555; font-size:22px; font-weight:bold; margin-top:0;">Falha no Carregamento <span style="color:#004b8d; font-size:18px; margin-left:10px;">| Ref: {mes_atual_str} (Meta: {meta_f})</span></p></div>''', unsafe_allow_html=True)

    df_f = df_atual[df_atual["MES_ANO"] == mes_atual_str]
    df_c = df_f[df_f["TIPO DE FALHAS"].str.contains("CARREGAMENTO", na=False, case=False)]
    
    DIAS_UTEIS_MES = 20
    primeiro_dia = hoje.replace(day=1)
    dias_passados_real = np.busday_count(primeiro_dia.date(), hoje.date())
    dias_passados_real = max(dias_passados_real, 1) 
    dias_para_media = min(dias_passados_real, DIAS_UTEIS_MES)
    dias_restantes = max(DIAS_UTEIS_MES - dias_para_media, 0)

    pontos_hoje = df_c["PONTUAÇÃO"].sum()
    media_diaria_f = pontos_hoje / dias_para_media
    proj_final = pontos_hoje + (media_diaria_f * dias_restantes)

    fig_g = go.Figure(go.Indicator(
        mode = "gauge+number+delta", value = proj_final,
        delta = {'reference': meta_f, 'increasing': {'color': "red"}, 'decreasing': {'color': "green"}},
        gauge = {
            'axis': {'range': [None, meta_f + 20]}, 
            'bar': {'color': "#333"}, 
            'steps': [
                {'range': [0, limite_verde], 'color': '#28A745'}, 
                {'range': [limite_verde, meta_f], 'color': '#FFC107'}, 
                {'range': [meta_f, meta_f+20], 'color': '#FF4B4B'}
            ],
            'threshold': {'line': {'color': "black", 'width': 6}, 'thickness': 0.8, 'value': proj_final}
        },
        title = {'text': f"Expectativa Final: {int(proj_final)} pts", 'font': {'size': 24}}))
    fig_g.update_layout(height=450, margin=dict(t=100, b=0, l=50, r=50))
    st.plotly_chart(fig_g, use_container_width=True)

    st.markdown("""<style>.metric-container { display: flex; justify-content: center; gap: 20px; padding: 10px; }
    .metric-card-falhas { background-color: #f8f9fa; border-top: 5px solid #004b8d; box-shadow: 2px 2px 10px rgba(0,0,0,0.1); padding: 15px; border-radius: 10px; text-align: center; width: 280px; }
    .metric-label { font-size: 16px; color: #555; font-weight: bold; margin-bottom: 5px; }
    .metric-value-falhas { font-size: 32px; color: #004b8d; font-weight: 800; }</style>""", unsafe_allow_html=True)

    st.markdown(f'''<div class="metric-container">
        <div class="metric-card-falhas"><div class="metric-label">Acumulado Real</div><div class="metric-value-falhas">{int(pontos_hoje)} pts</div></div>
        <div class="metric-card-falhas"><div class="metric-label">Média p/ Dia Útil</div><div class="metric-value-falhas">{media_diaria_f:.2f}</div></div>
        <div class="metric-card-falhas"><div class="metric-label">Dias Úteis Restantes</div><div class="metric-value-falhas">{int(dias_restantes)}</div></div>
    </div>''', unsafe_allow_html=True)