"""
pages/validar_escala.py — Validação de escalas
"""

import streamlit as st
from core.gerador import listar_escalas, get_escala
from core.validacao import validar_escala


def mostrar():
    st.markdown("""
    <div class="main-header">
        <div><h1>✅ Validar Escala</h1>
        <p>Verificar regras operacionais, acumulações e completude</p></div>
    </div>""", unsafe_allow_html=True)

    escalas = listar_escalas()
    if not escalas:
        st.info("Nenhuma escala criada ainda.")
        return

    opcoes = {f"ID {e['id']} — {e['data']} ({e['turno']}) [{e['estado']}]": e["id"] for e in escalas}
    sel = st.selectbox("Selecionar Escala", list(opcoes.keys()))
    eid = opcoes[sel]

    if st.button("🔍 Validar Agora", type="primary"):
        resultado = validar_escala(eid)
        if not resultado:
            st.error("Escala não encontrada.")
            return

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("✅ Funções Preenchidas")
            for p in resultado["preenchidas"]:
                st.markdown(f'<div class="alerta-ok">{p}</div>', unsafe_allow_html=True)

            st.subheader("❌ Funções em Falta")
            if resultado["em_falta"]:
                for f in resultado["em_falta"]:
                    st.markdown(f'<div class="alerta-erro">{f}</div>', unsafe_allow_html=True)
            else:
                st.success("Todas as funções preenchidas!")

            st.subheader("🔁 Acumulações")
            if resultado["acumulacoes"]:
                for a in resultado["acumulacoes"]:
                    st.markdown(f'<div class="alerta-warn">{a}</div>', unsafe_allow_html=True)
            else:
                st.info("Sem acumulações.")

        with col2:
            st.subheader("✅ Regras Cumpridas")
            for r in resultado["regras_cumpridas"]:
                st.markdown(f'<div class="alerta-ok">{r}</div>', unsafe_allow_html=True)

            st.subheader("❌ Regras Não Cumpridas")
            if resultado["regras_nao_cumpridas"]:
                for r in resultado["regras_nao_cumpridas"]:
                    st.markdown(f'<div class="alerta-erro">{r}</div>', unsafe_allow_html=True)
            else:
                st.success("Todas as regras cumpridas!")

            st.subheader("⚠️ Avisos Operacionais")
            for a in resultado["avisos"]:
                st.markdown(f'<div class="alerta-warn">{a}</div>', unsafe_allow_html=True)

            st.subheader("💡 Sugestões de Correção")
            for s in resultado["sugestoes"]:
                st.markdown(f"• {s}")
