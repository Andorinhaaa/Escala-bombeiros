"""
pages/gestao_qualificacoes.py — Visão geral de qualificações por bombeiro
"""

import streamlit as st
from core.bombeiros import listar_bombeiros, get_qualificacoes, set_qualificacoes, QUALIFICACOES_DISPONIVEIS


def mostrar():
    st.markdown("""
    <div class="main-header">
        <div><h1>📋 Gestão de Qualificações</h1>
        <p>Editar qualificações de todos os bombeiros</p></div>
    </div>""", unsafe_allow_html=True)

    bombeiros = listar_bombeiros(apenas_ativos=False)
    if not bombeiros:
        st.info("Nenhum bombeiro cadastrado.")
        return

    # Matriz de qualificações
    st.subheader("Matriz de Qualificações")

    header = "| Bombeiro | " + " | ".join([q.replace("Condutor de ", "Cond. ") for q in QUALIFICACOES_DISPONIVEIS]) + " |"
    sep = "|---|" + "|".join(["---"] * len(QUALIFICACOES_DISPONIVEIS)) + "|"
    rows = [header, sep]

    for b in bombeiros:
        quals = get_qualificacoes(b["id"])
        cells = [b["nome"]] + ["✅" if q in quals else "—" for q in QUALIFICACOES_DISPONIVEIS]
        rows.append("| " + " | ".join(cells) + " |")

    st.markdown("\n".join(rows))

    st.markdown("---")
    st.subheader("✏️ Editar Qualificações")

    selecionado = st.selectbox("Bombeiro", [b["nome"] for b in bombeiros])
    b = next(b for b in bombeiros if b["nome"] == selecionado)
    quals_atuais = get_qualificacoes(b["id"])

    with st.form(f"quals_{b['id']}"):
        st.markdown(f"**{b['nome']}** — {b.get('hierarquia_nome', '?')}")
        quals_sel = []
        cols = st.columns(2)
        for i, q in enumerate(QUALIFICACOES_DISPONIVEIS):
            if cols[i % 2].checkbox(q, value=q in quals_atuais, key=f"qm_{b['id']}_{i}"):
                quals_sel.append(q)
        if st.form_submit_button("💾 Guardar", type="primary"):
            set_qualificacoes(b["id"], quals_sel)
            st.success(f"Qualificações de {b['nome']} atualizadas!")
            st.rerun()
