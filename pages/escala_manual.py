"""
pages/escala_manual.py — Criação e edição manual de escalas
"""

import streamlit as st
from datetime import date
from core.gerador import criar_escala_db, get_escala, listar_escalas, guardar_escala
from core.bombeiros import listar_bombeiros, get_qualificacoes
from core.database import get_connection
from datetime import datetime


ESTRUTURA_ESCALA = {
    "1a_linha": {
        "label": "🔴 1.ª Linha",
        "funcoes": {
            "chefe": ("Chefe de Linha", 1),
            "tas": ("TAS", 1),
            "elementos": ("Elemento", 3),
            "condutor": ("Condutor", 1),
        },
    },
    "2a_linha": {
        "label": "🔵 2.ª Linha",
        "funcoes": {
            "chefe": ("Chefe de Linha", 1),
            "tas": ("TAS", 1),
            "elementos": ("Elemento", 3),
            "condutor": ("Condutor", 1),
        },
    },
    "ambulancia_01": {
        "label": "🟢 Ambulância 01",
        "funcoes": {
            "tas": ("TAS", 1),
            "condutor_tat": ("Condutor / TAT", 1),
        },
    },
    "ambulancia_02": {
        "label": "🟡 Ambulância 02",
        "funcoes": {
            "tas": ("TAS/Condutor", 2),
        },
    },
    "outros_servicos": {
        "label": "🟣 Outros Serviços",
        "funcoes": {
            "condutor_pesados": ("Condutor Pesados", 1),
            "elemento": ("Elemento", 1),
        },
    },
    "bombeiro_dia": {
        "label": "🩷 Bombeiro do Dia",
        "funcoes": {
            "bombeiro": ("Bombeiro do Dia", 1),
        },
    },
}


def mostrar():
    st.markdown("""
    <div class="main-header">
        <div><h1>🗓️ Criar Escala Manual</h1>
        <p>Construir ou editar escalas manualmente com validação em tempo real</p></div>
    </div>""", unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["➕ Nova Escala", "✏️ Editar Escala Existente"])

    with tab1:
        _nova_escala()

    with tab2:
        _editar_existente()


def _nova_escala():
    col1, col2 = st.columns(2)
    data_escala = col1.date_input("📅 Data", value=date.today(), key="manual_data")
    turno = col2.selectbox("🕐 Turno", ["dia", "noite"], key="manual_turno")

    bombeiros = listar_bombeiros(apenas_ativos=True)
    opcoes_b = {b["nome"]: b["id"] for b in bombeiros}
    opcoes_lista = ["— Não atribuído —"] + list(opcoes_b.keys())

    atribuicoes = {}
    st.markdown("---")
    st.subheader("Preencher Escala")

    incompatibilidades = []

    for linha_key, config in ESTRUTURA_ESCALA.items():
        st.markdown(f"#### {config['label']}")
        atribuicoes[linha_key] = {}
        cols_linha = st.columns(len(config["funcoes"]))

        for i, (func_key, (func_label, qtd)) in enumerate(config["funcoes"].items()):
            atribuicoes[linha_key][func_key] = []
            with cols_linha[i]:
                st.markdown(f"**{func_label}** (×{qtd})")
                for j in range(qtd):
                    sel = st.selectbox(
                        f"{func_label} {j+1}",
                        opcoes_lista,
                        key=f"manual_{linha_key}_{func_key}_{j}",
                        label_visibility="collapsed"
                    )
                    if sel != "— Não atribuído —":
                        bid = opcoes_b[sel]
                        atribuicoes[linha_key][func_key].append(bid)

                        # Validação em tempo real
                        b = next(b for b in bombeiros if b["id"] == bid)
                        quals = get_qualificacoes(bid)

                        if func_key == "chefe" and not b.get("pode_ser_chefe", 0):
                            incompatibilidades.append(f"⚠️ {sel} pode não ter hierarquia suficiente para chefe em {config['label']}.")
                        if func_key == "tas" and "TAS" not in quals:
                            incompatibilidades.append(f"❌ {sel} não tem qualificação TAS!")
                        if func_key == "condutor_tat" and "TAT" not in quals:
                            incompatibilidades.append(f"❌ {sel} não tem qualificação TAT!")
                        if func_key == "condutor_pesados" and "Condutor de Pesados" not in quals:
                            incompatibilidades.append(f"❌ {sel} não tem qualificação de Condutor de Pesados!")

        st.markdown("")

    # Alertas em tempo real
    if incompatibilidades:
        st.markdown("---")
        st.subheader("⚠️ Incompatibilidades Detectadas")
        for inc in incompatibilidades:
            css = "alerta-erro" if inc.startswith("❌") else "alerta-warn"
            st.markdown(f'<div class="{css}">{inc}</div>', unsafe_allow_html=True)

    # Verificar acumulações
    todos_bids = []
    for linha, funcs in atribuicoes.items():
        for func, bids in funcs.items():
            todos_bids.extend([(bid, linha, func) for bid in bids])

    bid_linhas = {}
    for bid, linha, func in todos_bids:
        if bid not in bid_linhas:
            bid_linhas[bid] = []
        bid_linhas[bid].append((linha, func))

    acumulacoes = {bid: linhas for bid, linhas in bid_linhas.items() if len(linhas) > 1}
    if acumulacoes:
        st.markdown("---")
        st.subheader("🔁 Acumulações")
        for bid, linhas in acumulacoes.items():
            b = next((b for b in bombeiros if b["id"] == bid), None)
            nome = b["nome"] if b else str(bid)
            desc = " + ".join([f"{l}/{f}" for l, f in linhas])
            st.markdown(f'<div class="alerta-warn">🔁 <b>{nome}</b>: {desc}</div>', unsafe_allow_html=True)

    st.markdown("---")
    col_j, col_s = st.columns([3, 1])
    justificacao = col_j.text_input("Justificação para exceções (opcional)")

    if col_s.button("💾 Guardar Escala", type="primary", use_container_width=True):
        eid = criar_escala_db(data_escala, turno, automatica=False)
        guardar_escala(eid, atribuicoes, turno, str(data_escala))

        if justificacao:
            conn = get_connection()
            conn.execute(
                "INSERT INTO alteracoes_manuais (escala_id, descricao, timestamp) VALUES (?, ?, ?)",
                (eid, f"Escala manual criada: {justificacao}", datetime.now().isoformat()),
            )
            conn.commit()
            conn.close()

        st.success(f"✅ Escala guardada com sucesso! (ID: {eid})")
        st.rerun()


def _editar_existente():
    escalas = listar_escalas()
    if not escalas:
        st.info("Nenhuma escala criada ainda.")
        return

    opcoes = {f"ID {e['id']} — {e['data']} ({e['turno']}) [{e['estado']}]": e["id"] for e in escalas}
    sel = st.selectbox("Selecionar escala para editar", list(opcoes.keys()))
    eid = opcoes[sel]

    escala, funcoes = get_escala(eid)
    if not escala:
        st.error("Escala não encontrada.")
        return

    st.markdown(f"**Data:** {escala['data']} | **Turno:** {escala['turno']} | **Estado:** {escala['estado']}")

    # Mostrar atribuições atuais
    st.subheader("Atribuições Atuais")
    if funcoes:
        tabela_html = """<table class="escala-table">
        <thead><tr><th>Linha</th><th>Função</th><th>Bombeiro</th><th>Nº Mec.</th></tr></thead><tbody>"""
        for f in funcoes:
            tabela_html += f"<tr><td>{f['linha']}</td><td>{f['funcao']}</td><td>{f['nome']}</td><td>{f['numero_mecanografico']}</td></tr>"
        tabela_html += "</tbody></table>"
        st.markdown(tabela_html, unsafe_allow_html=True)
    else:
        st.caption("Sem atribuições.")

    # Registar alteração manual
    st.markdown("---")
    st.subheader("📝 Registar Alteração Manual")
    with st.form(f"alt_manual_{eid}"):
        desc = st.text_area("Descrição da alteração *")
        if st.form_submit_button("📝 Registar"):
            if desc:
                conn = get_connection()
                conn.execute(
                    "INSERT INTO alteracoes_manuais (escala_id, descricao, timestamp) VALUES (?, ?, ?)",
                    (eid, desc, datetime.now().isoformat()),
                )
                conn.commit()
                conn.close()
                st.success("Alteração registada!")
                st.rerun()

    # Histórico de alterações
    conn = get_connection()
    alts = conn.execute(
        "SELECT * FROM alteracoes_manuais WHERE escala_id = ? ORDER BY timestamp DESC",
        (eid,)
    ).fetchall()
    conn.close()

    if alts:
        st.subheader("📁 Histórico de Alterações")
        for a in alts:
            st.markdown(f"🕐 `{a['timestamp'][:16]}` — {a['descricao']}")
