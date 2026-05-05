"""
pages/historico.py — Histórico de escalas e alterações
"""

import streamlit as st
from core.gerador import listar_escalas, get_escala
from core.database import get_connection


def mostrar():
    st.markdown("""
    <div class="main-header">
        <div><h1>📁 Histórico</h1>
        <p>Consultar escalas anteriores e registo de alterações</p></div>
    </div>""", unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["📅 Escalas", "📝 Alterações Manuais"])

    with tab1:
        _historico_escalas()

    with tab2:
        _alteracoes_manuais()


def _historico_escalas():
    escalas = listar_escalas()
    if not escalas:
        st.info("Nenhuma escala registada.")
        return

    col_f1, col_f2 = st.columns(2)
    filtro_turno = col_f1.selectbox("Turno", ["Todos", "dia", "noite"])
    filtro_estado = col_f2.selectbox("Estado", ["Todos", "rascunho", "confirmada"])

    escalas_f = escalas
    if filtro_turno != "Todos":
        escalas_f = [e for e in escalas_f if e["turno"] == filtro_turno]
    if filtro_estado != "Todos":
        escalas_f = [e for e in escalas_f if e["estado"] == filtro_estado]

    for e in escalas_f:
        with st.expander(f"📅 {e['data']} | {e['turno'].title()} | {e['estado'].title()} | {'🤖' if e['gerado_automaticamente'] else '✍️'}"):
            escala, funcoes = get_escala(e["id"])
            if funcoes:
                tabela_html = """<table class="escala-table">
                <thead><tr><th>Linha</th><th>Função</th><th>Bombeiro</th><th>Nº Mec.</th></tr></thead><tbody>"""
                linhas_ord = ["1a_linha", "2a_linha", "ambulancia_01", "ambulancia_02", "outros_servicos", "bombeiro_dia"]
                funcoes_ord = sorted(funcoes, key=lambda f: (linhas_ord.index(f["linha"]) if f["linha"] in linhas_ord else 99, f["funcao"]))
                for f in funcoes_ord:
                    tabela_html += f"<tr><td>{f['linha']}</td><td>{f['funcao']}</td><td>{f['nome']}</td><td>{f['numero_mecanografico']}</td></tr>"
                tabela_html += "</tbody></table>"
                st.markdown(tabela_html, unsafe_allow_html=True)
            else:
                st.caption("Sem atribuições registadas.")


def _alteracoes_manuais():
    conn = get_connection()
    alts = conn.execute(
        """SELECT am.*, e.data, e.turno
           FROM alteracoes_manuais am
           JOIN escalas e ON am.escala_id = e.id
           ORDER BY am.timestamp DESC LIMIT 100"""
    ).fetchall()
    conn.close()

    if not alts:
        st.info("Nenhuma alteração manual registada.")
        return

    for a in alts:
        st.markdown(f"🕐 `{a['timestamp'][:16]}` | **Escala {a['escala_id']}** ({a['data']} {a['turno']}) — {a['descricao']}")
