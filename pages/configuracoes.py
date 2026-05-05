"""
pages/configuracoes.py — Regras configuráveis da aplicação
"""

import streamlit as st
from core.database import get_connection, set_regra


def mostrar():
    st.markdown("""
    <div class="main-header">
        <div><h1>🔧 Configurações</h1>
        <p>Ajustar regras operacionais sem alterar o código</p></div>
    </div>""", unsafe_allow_html=True)

    conn = get_connection()
    regras = conn.execute("SELECT * FROM regras ORDER BY chave").fetchall()
    conn.close()

    regras = [dict(r) for r in regras]

    st.subheader("Regras Operacionais")
    st.info("As alterações são guardadas imediatamente e afetam a geração automática de escalas.")

    with st.form("configuracoes"):
        novos_valores = {}
        for r in regras:
            st.markdown(f"**{r['descricao'] or r['chave']}**")
            st.caption(f"Chave: `{r['chave']}`")

            if r["tipo"] == "booleano":
                val = st.checkbox(
                    "Ativado",
                    value=r["valor"] == "1",
                    key=f"reg_{r['chave']}",
                    help=r["descricao"] or "",
                )
                novos_valores[r["chave"]] = "1" if val else "0"
            elif r["tipo"] == "inteiro":
                val = st.number_input(
                    "Valor",
                    value=int(r["valor"]),
                    step=1,
                    min_value=0,
                    key=f"reg_{r['chave']}",
                    help=r["descricao"] or "",
                )
                novos_valores[r["chave"]] = str(int(val))
            elif r["tipo"] == "decimal":
                val = st.number_input(
                    "Valor",
                    value=float(r["valor"]),
                    step=0.1,
                    min_value=0.0,
                    max_value=10.0,
                    key=f"reg_{r['chave']}",
                    help=r["descricao"] or "",
                )
                novos_valores[r["chave"]] = str(round(val, 2))
            else:
                val = st.text_input(
                    "Valor",
                    value=r["valor"],
                    key=f"reg_{r['chave']}",
                    help=r["descricao"] or "",
                )
                novos_valores[r["chave"]] = val

            st.markdown("---")

        if st.form_submit_button("💾 Guardar Todas as Configurações", type="primary"):
            for chave, valor in novos_valores.items():
                set_regra(chave, valor)
            st.success("✅ Configurações guardadas com sucesso!")
            st.rerun()

    # Adicionar nova regra
    st.markdown("---")
    st.subheader("➕ Adicionar Nova Regra")
    with st.form("nova_regra"):
        col1, col2 = st.columns(2)
        chave = col1.text_input("Chave (sem espaços)")
        valor = col2.text_input("Valor inicial")
        descricao = st.text_input("Descrição")
        tipo = st.selectbox("Tipo", ["texto", "inteiro", "decimal", "booleano"])
        if st.form_submit_button("Adicionar"):
            if chave and valor:
                conn = get_connection()
                try:
                    conn.execute(
                        "INSERT INTO regras (chave, valor, descricao, tipo) VALUES (?, ?, ?, ?)",
                        (chave.strip().replace(" ", "_"), valor, descricao, tipo),
                    )
                    conn.commit()
                    st.success(f"Regra '{chave}' adicionada!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro: {e}")
                finally:
                    conn.close()
