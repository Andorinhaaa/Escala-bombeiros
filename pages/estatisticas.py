"""
pages/estatisticas.py — Dashboard estatístico por bombeiro
"""

import streamlit as st
from core.bombeiros import listar_bombeiros, get_estatisticas
from core.database import get_connection


def mostrar():
    st.markdown("""
    <div class="main-header">
        <div><h1>📊 Estatísticas</h1>
        <p>Análise de serviços, distribuição e saturação por bombeiro</p></div>
    </div>""", unsafe_allow_html=True)

    bombeiros = listar_bombeiros(apenas_ativos=False)
    if not bombeiros:
        st.info("Sem dados para apresentar.")
        return

    # Métricas globais
    conn = get_connection()
    total_escalas = conn.execute("SELECT COUNT(*) as c FROM escalas").fetchone()["c"]
    total_servicos = conn.execute("SELECT COUNT(*) as c FROM historico_funcoes").fetchone()["c"]
    total_bombeiros = len(bombeiros)
    conn.close()

    col1, col2, col3 = st.columns(3)
    col1.metric("📅 Total de Escalas", total_escalas)
    col2.metric("🧑‍🚒 Total de Bombeiros", total_bombeiros)
    col3.metric("📋 Total de Serviços Registados", total_servicos)

    st.markdown("---")

    # Tabela de estatísticas por bombeiro
    st.subheader("Estatísticas por Bombeiro")

    tabela_html = """<table class="escala-table">
    <thead><tr>
        <th>Bombeiro</th><th>Hierarquia</th>
        <th>Total</th><th>Dia</th><th>Noite</th>
        <th>1.ª Linha</th><th>2.ª Linha</th><th>Amb.01</th><th>Amb.02</th>
        <th>Outros</th><th>B.Dia</th><th>Prevenções</th>
    </tr></thead><tbody>"""

    for b in bombeiros:
        stats = get_estatisticas(b["id"])

        # Contar por linha específica
        def count_linha(linha):
            return sum(1 for s in stats.get("por_funcao", []) if s["linha"] == linha)

        tabela_html += f"""<tr>
            <td><b>{b['nome']}</b></td>
            <td>{b.get('hierarquia_nome', '?')}</td>
            <td><b>{stats.get('total_servicos', 0)}</b></td>
            <td>{stats.get('turnos_dia', 0)}</td>
            <td>{stats.get('turnos_noite', 0)}</td>
            <td>{count_linha('1a_linha')}</td>
            <td>{count_linha('2a_linha')}</td>
            <td>{count_linha('ambulancia_01')}</td>
            <td>{count_linha('ambulancia_02')}</td>
            <td>{count_linha('outros_servicos')}</td>
            <td>{stats.get('bombeiro_dia', 0)}</td>
            <td>{stats.get('prevencoes', 0)}</td>
        </tr>"""

    tabela_html += "</tbody></table>"
    st.markdown(tabela_html, unsafe_allow_html=True)

    st.markdown("---")

    # Detalhe por bombeiro
    st.subheader("🔎 Detalhe Individual")
    selecionado = st.selectbox("Bombeiro", [b["nome"] for b in bombeiros])
    b = next(b for b in bombeiros if b["nome"] == selecionado)
    stats = get_estatisticas(b["id"])

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(f"**Total de serviços:** {stats.get('total_servicos', 0)}")
        st.markdown(f"**Turnos de dia:** {stats.get('turnos_dia', 0)}")
        st.markdown(f"**Turnos de noite:** {stats.get('turnos_noite', 0)}")
        st.markdown(f"**Prevenções:** {stats.get('prevencoes', 0)}")
        st.markdown(f"**Bombeiro do Dia:** {stats.get('bombeiro_dia', 0)} vezes")

    with col_b:
        st.markdown("**Por Função:**")
        for f in stats.get("por_funcao", []):
            st.markdown(f"• {f['linha']} / {f['funcao']}: **{f['c']}** vezes")
        if not stats.get("por_funcao"):
            st.caption("Sem histórico de funções.")

    # Índice de saturação
    total = stats.get("total_servicos", 0)
    if total_escalas > 0:
        saturacao = round((total / total_escalas) * 100, 1)
        st.markdown(f"**Índice de participação:** {saturacao}% das escalas")
        if saturacao > 80:
            st.warning("⚠️ Bombeiro com alta taxa de participação — verificar sobrecarga.")
        elif saturacao < 20 and total_escalas > 5:
            st.info("ℹ️ Bombeiro com baixa participação — considerar incluir mais.")
