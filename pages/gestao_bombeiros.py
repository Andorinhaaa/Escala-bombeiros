"""
pages/gestao_bombeiros.py — Gestão de Bombeiros
"""

import streamlit as st
from core.bombeiros import (
    listar_bombeiros, get_bombeiro, criar_bombeiro, atualizar_bombeiro, eliminar_bombeiro,
    get_qualificacoes, set_qualificacoes, get_funcoes, set_funcoes,
    get_indisponibilidades, adicionar_indisponibilidade, remover_indisponibilidade,
    listar_hierarquias, QUALIFICACOES_DISPONIVEIS, FUNCOES_DISPONIVEIS,
)
from datetime import date


def mostrar():
    st.markdown("""
    <div class="main-header">
        <div><h1>👤 Gestão de Bombeiros</h1>
        <p>Adicionar, editar e gerir perfis de bombeiros</p></div>
    </div>""", unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["📋 Lista de Bombeiros", "➕ Adicionar Bombeiro"])

    with tab1:
        _listar(True)

    with tab2:
        _formulario_criar()


def _listar(apenas_ativos):
    col_f1, col_f2 = st.columns([3, 1])
    with col_f1:
        pesquisa = st.text_input("🔍 Pesquisar", placeholder="Nome ou número mecanográfico...")
    with col_f2:
        mostrar_inativos = st.checkbox("Mostrar Inativos", value=False)

    bombeiros = listar_bombeiros(apenas_ativos=not mostrar_inativos)
    if pesquisa:
        pesquisa_l = pesquisa.lower()
        bombeiros = [b for b in bombeiros if pesquisa_l in b["nome"].lower() or pesquisa_l in b["numero_mecanografico"].lower()]

    if not bombeiros:
        st.info("Nenhum bombeiro encontrado.")
        return

    for b in bombeiros:
        with st.expander(f"{'🟢' if b['estado'] == 'ativo' else '🔴'} **{b['nome']}** — {b.get('hierarquia_nome', '?')} | Nº {b['numero_mecanografico']}"):
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown(f"**Estado:** {'✅ Ativo' if b['estado'] == 'ativo' else '❌ Inativo'}")
                st.markdown(f"**Piquete:** {b.get('piquete') or '—'}")
                st.markdown(f"**Hierarquia:** {b.get('hierarquia_nome', '?')}")

            with col2:
                quals = get_qualificacoes(b["id"])
                st.markdown(f"**Qualificações ({len(quals)}):**")
                for q in quals:
                    st.markdown(f"  • {q}")
                if not quals:
                    st.caption("Sem qualificações")

            with col3:
                funcs = get_funcoes(b["id"])
                st.markdown(f"**Funções ({len(funcs)}):**")
                for f in funcs:
                    st.markdown(f"  • {f}")
                if not funcs:
                    st.caption("Sem funções definidas")

            if b.get("observacoes"):
                st.markdown(f"**Obs:** {b['observacoes']}")

            col_e1, col_e2, col_e3 = st.columns([1, 1, 2])
            with col_e1:
                if st.button("✏️ Editar", key=f"edit_{b['id']}"):
                    st.session_state["editar_bombeiro_id"] = b["id"]
                    st.rerun()
            with col_e2:
                if st.button("🗑️ Eliminar", key=f"del_{b['id']}"):
                    eliminar_bombeiro(b["id"])
                    st.success(f"Bombeiro {b['nome']} eliminado.")
                    st.rerun()

            # Indisponibilidades
            indisp = get_indisponibilidades(b["id"])
            if indisp:
                st.markdown("**Indisponibilidades:**")
                for i in indisp:
                    c1, c2 = st.columns([3, 1])
                    with c1:
                        st.markdown(f"📅 {i['data_inicio']} → {i['data_fim']} — {i['motivo'] or 'Sem motivo'}")
                    with c2:
                        if st.button("❌", key=f"rmi_{i['id']}"):
                            remover_indisponibilidade(i["id"])
                            st.rerun()

            with st.form(f"indisp_form_{b['id']}"):
                st.markdown("**Adicionar indisponibilidade:**")
                c1, c2, c3 = st.columns(3)
                di = c1.date_input("Início", key=f"di_{b['id']}")
                df = c2.date_input("Fim", key=f"df_{b['id']}")
                mot = c3.text_input("Motivo", key=f"mot_{b['id']}")
                if st.form_submit_button("Adicionar"):
                    adicionar_indisponibilidade(b["id"], di, df, mot)
                    st.success("Indisponibilidade adicionada.")
                    st.rerun()

    # Modal de edição
    if "editar_bombeiro_id" in st.session_state:
        bid = st.session_state["editar_bombeiro_id"]
        _formulario_editar(bid)


def _formulario_criar():
    hierarquias = listar_hierarquias()
    hier_opts = {h["nome"]: h["id"] for h in hierarquias}

    with st.form("criar_bombeiro"):
        st.subheader("Novo Bombeiro")
        col1, col2 = st.columns(2)
        nome = col1.text_input("Nome completo *")
        numero = col2.text_input("Número mecanográfico *")
        col3, col4 = st.columns(2)
        estado = col3.selectbox("Estado", ["ativo", "inativo"])
        piquete = col4.selectbox("Piquete", ["A", "B", "—"])
        hierarquia_nome = st.selectbox("Hierarquia *", list(hier_opts.keys()))
        ordem = st.number_input("Ordem hierárquica (tiebreaker)", min_value=0, value=0)
        observacoes = st.text_area("Observações")

        st.markdown("**Qualificações**")
        quals_sel = []
        cols = st.columns(2)
        for i, q in enumerate(QUALIFICACOES_DISPONIVEIS):
            if cols[i % 2].checkbox(q, key=f"qual_new_{i}"):
                quals_sel.append(q)

        st.markdown("**Funções**")
        funcs_sel = []
        colsf = st.columns(2)
        for i, f in enumerate(FUNCOES_DISPONIVEIS):
            if colsf[i % 2].checkbox(f, key=f"func_new_{i}"):
                funcs_sel.append(f)

        submitted = st.form_submit_button("✅ Criar Bombeiro", type="primary")
        if submitted:
            if not nome or not numero:
                st.error("Nome e número mecanográfico são obrigatórios.")
            else:
                piq_val = piquete if piquete != "—" else None
                bid = criar_bombeiro(nome, numero, estado, piq_val, hier_opts[hierarquia_nome], ordem, observacoes)
                set_qualificacoes(bid, quals_sel)
                set_funcoes(bid, funcs_sel)
                st.success(f"✅ Bombeiro **{nome}** criado com sucesso!")
                st.rerun()


def _formulario_editar(bid):
    b = get_bombeiro(bid)
    if not b:
        return

    hierarquias = listar_hierarquias()
    hier_opts = {h["nome"]: h["id"] for h in hierarquias}
    hier_idx = {h["id"]: h["nome"] for h in hierarquias}

    quals_atuais = get_qualificacoes(bid)
    funcs_atuais = get_funcoes(bid)

    st.markdown("---")
    st.subheader(f"✏️ Editar: {b['nome']}")

    with st.form(f"editar_bombeiro_{bid}"):
        col1, col2 = st.columns(2)
        nome = col1.text_input("Nome", value=b["nome"])
        numero = col2.text_input("Número", value=b["numero_mecanografico"])
        col3, col4 = st.columns(2)
        estado = col3.selectbox("Estado", ["ativo", "inativo"], index=0 if b["estado"] == "ativo" else 1)
        piq_opts = ["A", "B", "—"]
        piq_idx = piq_opts.index(b.get("piquete") or "—")
        piquete = col4.selectbox("Piquete", piq_opts, index=piq_idx)

        hier_nome_atual = hier_idx.get(b.get("hierarquia_id"), list(hier_opts.keys())[0])
        hier_lista = list(hier_opts.keys())
        hier_idx_sel = hier_lista.index(hier_nome_atual) if hier_nome_atual in hier_lista else 0
        hierarquia_nome = st.selectbox("Hierarquia", hier_lista, index=hier_idx_sel)
        ordem = st.number_input("Ordem hierárquica", min_value=0, value=b.get("ordem_hierarquica") or 0)
        observacoes = st.text_area("Observações", value=b.get("observacoes") or "")

        st.markdown("**Qualificações**")
        quals_sel = []
        cols = st.columns(2)
        for i, q in enumerate(QUALIFICACOES_DISPONIVEIS):
            if cols[i % 2].checkbox(q, value=q in quals_atuais, key=f"qual_edit_{bid}_{i}"):
                quals_sel.append(q)

        st.markdown("**Funções**")
        funcs_sel = []
        colsf = st.columns(2)
        for i, f in enumerate(FUNCOES_DISPONIVEIS):
            if colsf[i % 2].checkbox(f, value=f in funcs_atuais, key=f"func_edit_{bid}_{i}"):
                funcs_sel.append(f)

        col_s, col_c = st.columns(2)
        submitted = col_s.form_submit_button("💾 Guardar", type="primary")
        cancelar = col_c.form_submit_button("❌ Cancelar")

        if submitted:
            piq_val = piquete if piquete != "—" else None
            atualizar_bombeiro(bid, nome, numero, estado, piq_val, hier_opts[hierarquia_nome], ordem, observacoes)
            set_qualificacoes(bid, quals_sel)
            set_funcoes(bid, funcs_sel)
            del st.session_state["editar_bombeiro_id"]
            st.success("✅ Bombeiro atualizado!")
            st.rerun()

        if cancelar:
            del st.session_state["editar_bombeiro_id"]
            st.rerun()
