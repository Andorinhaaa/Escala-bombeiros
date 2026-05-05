"""
pages/gestao_hierarquias.py — Gestão de Hierarquias
"""

import streamlit as st
from core.bombeiros import listar_hierarquias, criar_hierarquia, atualizar_hierarquia, eliminar_hierarquia


def mostrar():
    st.markdown("""
    <div class="main-header">
        <div><h1>🏅 Gestão de Hierarquias</h1>
        <p>Configurar ordens e permissões de chefia</p></div>
    </div>""", unsafe_allow_html=True)

    hierarquias = listar_hierarquias()

    st.subheader("Hierarquias Existentes")

    tabela_html = """<table class="escala-table">
    <thead><tr><th>ID</th><th>Nome</th><th>Ordem</th><th>Pode ser Chefe</th><th>Ações</th></tr></thead><tbody>"""
    for h in hierarquias:
        chefe = "✅ Sim" if h["pode_ser_chefe"] else "❌ Não"
        tabela_html += f"<tr><td>{h['id']}</td><td><b>{h['nome']}</b></td><td>{h['ordem']}</td><td>{chefe}</td><td>—</td></tr>"
    tabela_html += "</tbody></table>"
    st.markdown(tabela_html, unsafe_allow_html=True)

    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("➕ Nova Hierarquia")
        with st.form("nova_hier"):
            nome = st.text_input("Nome *")
            ordem = st.number_input("Ordem (1 = mais baixa)", min_value=1, value=7)
            pode_chefe = st.checkbox("Pode ser Chefe de Linha")
            if st.form_submit_button("Criar", type="primary"):
                if nome:
                    criar_hierarquia(nome, ordem, pode_chefe)
                    st.success(f"Hierarquia '{nome}' criada!")
                    st.rerun()
                else:
                    st.error("Nome é obrigatório.")

    with col2:
        st.subheader("✏️ Editar / Eliminar")
        if hierarquias:
            hier_sel = st.selectbox("Selecionar", [h["nome"] for h in hierarquias])
            h = next(h for h in hierarquias if h["nome"] == hier_sel)

            with st.form("editar_hier"):
                nome_e = st.text_input("Nome", value=h["nome"])
                ordem_e = st.number_input("Ordem", value=h["ordem"])
                chefe_e = st.checkbox("Pode ser Chefe", value=bool(h["pode_ser_chefe"]))
                col_a, col_b = st.columns(2)
                if col_a.form_submit_button("💾 Guardar", type="primary"):
                    atualizar_hierarquia(h["id"], nome_e, ordem_e, chefe_e)
                    st.success("Atualizado!")
                    st.rerun()
                if col_b.form_submit_button("🗑️ Eliminar"):
                    eliminar_hierarquia(h["id"])
                    st.success("Eliminado!")
                    st.rerun()
