"""
app.py — Ponto de entrada da aplicação Streamlit
Gestão de Escalas de Serviço — Bombeiros Sapadores
"""

import streamlit as st
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.database import init_db

# Inicializar BD
init_db()

st.set_page_config(
    page_title="Escalas · Bombeiros Sapadores",
    page_icon="🚒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- CSS personalizado ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&family=DM+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    border-right: 1px solid #e94560;
}

[data-testid="stSidebar"] * {
    color: #e0e0e0 !important;
}

[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
    color: #e94560 !important;
    font-weight: 700 !important;
}

/* Botões do menu */
[data-testid="stSidebar"] .stRadio label {
    font-size: 14px !important;
    padding: 4px 0 !important;
}

/* Header principal */
.main-header {
    background: linear-gradient(135deg, #1a1a2e, #e94560);
    padding: 1.5rem 2rem;
    border-radius: 12px;
    margin-bottom: 1.5rem;
    display: flex;
    align-items: center;
    gap: 1rem;
}

.main-header h1 {
    color: white !important;
    margin: 0;
    font-size: 1.8rem;
    font-weight: 700;
}

.main-header p {
    color: rgba(255,255,255,0.8);
    margin: 0;
    font-size: 0.9rem;
}

/* Cards de métricas */
.metric-card {
    background: white;
    border: 1px solid #e5e7eb;
    border-left: 4px solid #e94560;
    border-radius: 10px;
    padding: 1.2rem;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}

/* Badges de estado */
.badge-ativo { background: #d1fae5; color: #065f46; padding: 2px 10px; border-radius: 20px; font-size: 12px; font-weight: 600; }
.badge-inativo { background: #fee2e2; color: #991b1b; padding: 2px 10px; border-radius: 20px; font-size: 12px; font-weight: 600; }
.badge-dia { background: #fef3c7; color: #92400e; padding: 2px 10px; border-radius: 20px; font-size: 12px; font-weight: 600; }
.badge-noite { background: #ede9fe; color: #4c1d95; padding: 2px 10px; border-radius: 20px; font-size: 12px; font-weight: 600; }

/* Tabelas customizadas */
.escala-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
}
.escala-table th {
    background: #1a1a2e;
    color: white;
    padding: 10px 14px;
    text-align: left;
    font-weight: 600;
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}
.escala-table td {
    padding: 9px 14px;
    border-bottom: 1px solid #f1f5f9;
    vertical-align: middle;
}
.escala-table tr:hover td { background: #f8fafc; }

/* Linha colorida por seção */
.linha-1a { border-left: 3px solid #e94560; }
.linha-2a { border-left: 3px solid #3b82f6; }
.linha-amb01 { border-left: 3px solid #10b981; }
.linha-amb02 { border-left: 3px solid #f59e0b; }
.linha-outros { border-left: 3px solid #8b5cf6; }
.linha-bd { border-left: 3px solid #ec4899; }

/* Alertas */
.alerta-ok { background: #f0fdf4; border: 1px solid #86efac; border-radius: 8px; padding: 10px 14px; margin: 4px 0; color: #166534; }
.alerta-warn { background: #fffbeb; border: 1px solid #fcd34d; border-radius: 8px; padding: 10px 14px; margin: 4px 0; color: #92400e; }
.alerta-erro { background: #fef2f2; border: 1px solid #fca5a5; border-radius: 8px; padding: 10px 14px; margin: 4px 0; color: #991b1b; }

/* Botões de ação */
.stButton > button {
    border-radius: 8px !important;
    font-weight: 500 !important;
    font-family: 'DM Sans', sans-serif !important;
    transition: all 0.2s ease !important;
}

.stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(0,0,0,0.15) !important;
}

/* Expander */
.streamlit-expanderHeader {
    background: #f8fafc !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
}
</style>
""", unsafe_allow_html=True)


# --- Navegação sidebar ---
with st.sidebar:
    st.markdown("## 🚒 Bombeiros Sapadores")
    st.markdown("---")

    pagina = st.radio(
        "Navegação",
        options=[
            "🏠 Dashboard",
            "👤 Bombeiros",
            "🏅 Hierarquias",
            "📋 Qualificações",
            "🗓️ Criar Escala Manual",
            "⚙️ Gerar Escala Automática",
            "✅ Validar Escala",
            "📊 Estatísticas",
            "📁 Histórico",
            "🔧 Configurações",
        ],
        label_visibility="collapsed",
    )
    st.markdown("---")
    st.markdown("<small style='color:#888'>v1.0 · Gestão de Escalas</small>", unsafe_allow_html=True)


# --- Roteamento ---
if pagina == "🏠 Dashboard":
    from pages.dashboard import mostrar
    mostrar()
elif pagina == "👤 Bombeiros":
    from pages.gestao_bombeiros import mostrar
    mostrar()
elif pagina == "🏅 Hierarquias":
    from pages.gestao_hierarquias import mostrar
    mostrar()
elif pagina == "📋 Qualificações":
    from pages.gestao_qualificacoes import mostrar
    mostrar()
elif pagina == "🗓️ Criar Escala Manual":
    from pages.escala_manual import mostrar
    mostrar()
elif pagina == "⚙️ Gerar Escala Automática":
    from pages.escala_automatica import mostrar
    mostrar()
elif pagina == "✅ Validar Escala":
    from pages.validar_escala import mostrar
    mostrar()
elif pagina == "📊 Estatísticas":
    from pages.estatisticas import mostrar
    mostrar()
elif pagina == "📁 Histórico":
    from pages.historico import mostrar
    mostrar()
elif pagina == "🔧 Configurações":
    from pages.configuracoes import mostrar
    mostrar()
