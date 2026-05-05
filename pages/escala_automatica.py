"""
pages/escala_automatica.py — Geração automática de escala
"""

import streamlit as st
from datetime import date
from core.gerador import gerar_escala, guardar_escala, criar_escala_db
from core.bombeiros import listar_bombeiros, get_qualificacoes
from core.database import get_connection


LINHAS_CONFIG = {
    "1a_linha": ("1.ª Linha", "linha-1a", "🔴"),
    "2a_linha": ("2.ª Linha", "linha-2a", "🔵"),
    "ambulancia_01": ("Ambulância 01", "linha-amb01", "🟢"),
    "ambulancia_02": ("Ambulância 02", "linha-amb02", "🟡"),
    "outros_servicos": ("Outros Serviços", "linha-outros", "🟣"),
    "bombeiro_dia": ("Bombeiro do Dia", "linha-bd", "🩷"),
}

FUNCAO_LABELS = {
    "chefe": "Chefe de Linha",
    "tas": "TAS",
    "elementos": "Elemento",
    "condutor": "Condutor",
    "condutor_tat": "Condutor / TAT",
    "condutor_pesados": "Condutor de Pesados",
    "elemento": "Elemento",
    "bombeiro": "Bombeiro do Dia",
}


def mostrar():
    st.markdown("""
    <div class="main-header">
        <div><h1>⚙️ Gerar Escala Automática</h1>
        <p>Algoritmo de geração com equilíbrio e validação de regras</p></div>
    </div>""", unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    data_escala = col1.date_input("📅 Data", value=date.today())
    turno = col2.selectbox("🕐 Turno", ["dia", "noite"])
    col3.markdown("<br>", unsafe_allow_html=True)

    if col3.button("⚡ Gerar Escala", type="primary", use_container_width=True):
        with st.spinner("A gerar escala automaticamente..."):
            atribuicoes, alertas, erros = gerar_escala(data_escala, turno)
            st.session_state["atribuicoes_geradas"] = atribuicoes
            st.session_state["alertas_gerados"] = alertas
            st.session_state["erros_gerados"] = erros
            st.session_state["data_escala_gen"] = data_escala
            st.session_state["turno_gen"] = turno

    if "atribuicoes_geradas" not in st.session_state:
        st.info("Configure os parâmetros e clique em **Gerar Escala**.")
        return

    atribuicoes = st.session_state["atribuicoes_geradas"]
    alertas = st.session_state["alertas_gerados"]
    erros = st.session_state["erros_gerados"]
    data_escala = st.session_state["data_escala_gen"]
    turno = st.session_state["turno_gen"]

    # Buscar nomes
    todos_bombeiros = {b["id"]: b for b in listar_bombeiros(apenas_ativos=False)}

    st.markdown("---")
    col_esc, col_val = st.columns([3, 2])

    with col_esc:
        st.subheader(f"📋 Escala Gerada — {data_escala.strftime('%d/%m/%Y')} | {'☀️ Dia' if turno == 'dia' else '🌙 Noite'}")

        for linha_key, (linha_label, linha_css, emoji) in LINHAS_CONFIG.items():
            st.markdown(f"### {emoji} {linha_label}")
            secao = atribuicoes.get(linha_key, {})
            if not any(secao.values()):
                st.caption("Nenhum elemento atribuído.")
                continue

            tabela_html = f"""<table class="escala-table">
            <thead><tr><th>Função</th><th>Bombeiro</th><th>Hierarquia</th><th>Qualificações</th></tr></thead><tbody>"""

            for funcao_key, bids in secao.items():
                for bid in bids:
                    b = todos_bombeiros.get(bid)
                    if not b:
                        continue
                    quals = get_qualificacoes(bid)
                    qual_str = ", ".join(quals[:3]) + ("..." if len(quals) > 3 else "")
                    funcao_label = FUNCAO_LABELS.get(funcao_key, funcao_key)
                    tabela_html += f"""<tr class="{linha_css}">
                        <td><strong>{funcao_label}</strong></td>
                        <td>{b['nome']}</td>
                        <td>{b.get('hierarquia_nome', '?')}</td>
                        <td><small style="color:#666">{qual_str or '—'}</small></td>
                    </tr>"""

            tabela_html += "</tbody></table>"
            st.markdown(tabela_html, unsafe_allow_html=True)
            st.markdown("")

    with col_val:
        st.subheader("🔍 Alertas e Validação")

        if erros:
            st.markdown("**❌ Erros:**")
            for e in erros:
                st.markdown(f'<div class="alerta-erro">{e}</div>', unsafe_allow_html=True)

        st.markdown("**📝 Alertas:**")
        for a in alertas:
            if a.startswith("✅"):
                css = "alerta-ok"
            elif a.startswith("⚠️"):
                css = "alerta-warn"
            else:
                css = "alerta-warn"
            st.markdown(f'<div class="{css}">{a}</div>', unsafe_allow_html=True)

        st.markdown("---")

        # Confirmar
        if not erros:
            if st.button("✅ Confirmar e Guardar Escala", type="primary", use_container_width=True):
                eid = criar_escala_db(data_escala, turno, automatica=True)
                guardar_escala(eid, atribuicoes, turno, str(data_escala))
                st.success(f"✅ Escala confirmada e guardada (ID: {eid})!")
                del st.session_state["atribuicoes_geradas"]
                st.rerun()
        else:
            st.warning("Corrija os erros antes de confirmar a escala.")
            if st.button("⚠️ Forçar Guardar (com erros)", use_container_width=True):
                eid = criar_escala_db(data_escala, turno, automatica=True)
                guardar_escala(eid, atribuicoes, turno, str(data_escala))
                st.warning(f"Escala guardada com avisos (ID: {eid}).")
                del st.session_state["atribuicoes_geradas"]
                st.rerun()

        if st.button("🔄 Regenerar", use_container_width=True):
            del st.session_state["atribuicoes_geradas"]
            st.rerun()
