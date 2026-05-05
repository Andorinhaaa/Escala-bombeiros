"""
pages/dashboard.py — Dashboard principal
"""

import streamlit as st
from core.database import get_connection
from core.bombeiros import listar_bombeiros
from core.gerador import listar_escalas
from datetime import date, timedelta


def mostrar():
    st.markdown("""
    <div class="main-header">
        <div>
            <h1>🚒 Dashboard Operacional</h1>
            <p>Visão geral do estado das escalas e do pessoal</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    bombeiros = listar_bombeiros(apenas_ativos=True)
    todos = listar_bombeiros(apenas_ativos=False)
    inativos = [b for b in todos if b["estado"] == "inativo"]
    escalas = listar_escalas()

    # --- Métricas gerais ---
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("🧑‍🚒 Bombeiros Ativos", len(bombeiros))
    with col2:
        st.metric("🚫 Inativos", len(inativos))
    with col3:
        st.metric("📅 Escalas Criadas", len(escalas))
    with col4:
        confirmadas = len([e for e in escalas if e["estado"] == "confirmada"])
        st.metric("✅ Escalas Confirmadas", confirmadas)

    st.markdown("---")

    col_a, col_b = st.columns([2, 1])

    with col_a:
        st.subheader("📅 Escalas Recentes")
        if not escalas:
            st.info("Nenhuma escala criada ainda.")
        else:
            tabela_html = """<table class="escala-table">
            <thead><tr>
                <th>Data</th><th>Turno</th><th>Estado</th><th>Tipo</th>
            </tr></thead><tbody>"""
            for e in escalas[:10]:
                turno_badge = f'<span class="badge-dia">Dia</span>' if e["turno"] == "dia" else f'<span class="badge-noite">Noite</span>'
                estado_badge = f'<span class="badge-ativo">{e["estado"].title()}</span>' if e["estado"] == "confirmada" else f'<span class="badge-inativo">{e["estado"].title()}</span>'
                tipo = "🤖 Automática" if e["gerado_automaticamente"] else "✍️ Manual"
                tabela_html += f"<tr><td>{e['data']}</td><td>{turno_badge}</td><td>{estado_badge}</td><td>{tipo}</td></tr>"
            tabela_html += "</tbody></table>"
            st.markdown(tabela_html, unsafe_allow_html=True)

    with col_b:
        st.subheader("👥 Distribuição Hierárquica")
        conn = get_connection()
        hier = conn.execute(
            """SELECT h.nome, COUNT(b.id) as total
               FROM hierarquias h
               LEFT JOIN bombeiros b ON b.hierarquia_id = h.id AND b.estado = 'ativo'
               GROUP BY h.id ORDER BY h.ordem DESC"""
        ).fetchall()
        conn.close()
        for h in hier:
            pct = h["total"] / max(len(bombeiros), 1)
            st.markdown(f"**{h['nome']}** — {h['total']}")
            st.progress(pct)

    st.markdown("---")

    # Disponibilidade hoje
    st.subheader(f"📋 Disponibilidade Hoje ({date.today().strftime('%d/%m/%Y')})")
    hoje = str(date.today())
    conn = get_connection()
    indisp_hoje = conn.execute(
        "SELECT b.nome FROM indisponibilidades i JOIN bombeiros b ON i.bombeiro_id = b.id WHERE date(i.data_inicio) <= date(?) AND date(i.data_fim) >= date(?)",
        (hoje, hoje)
    ).fetchall()
    conn.close()

    if indisp_hoje:
        nomes = ", ".join([r["nome"] for r in indisp_hoje])
        st.warning(f"⚠️ **Indisponíveis hoje:** {nomes}")
    else:
        st.success("✅ Todos os bombeiros ativos estão disponíveis hoje.")

    # Piquetes
    st.markdown("---")
    st.subheader("🔵🔴 Piquetes")
    col_p1, col_p2 = st.columns(2)
    piquete_a = [b for b in bombeiros if b.get("piquete") == "A"]
    piquete_b = [b for b in bombeiros if b.get("piquete") == "B"]

    with col_p1:
        st.markdown("**Grupo A (1.ª Linha)**")
        if piquete_a:
            for b in piquete_a:
                st.markdown(f"• {b['nome']} — *{b.get('hierarquia_nome', '?')}*")
        else:
            st.caption("Sem elementos no Grupo A")

    with col_p2:
        st.markdown("**Grupo B (2.ª Linha)**")
        if piquete_b:
            for b in piquete_b:
                st.markdown(f"• {b['nome']} — *{b.get('hierarquia_nome', '?')}*")
        else:
            st.caption("Sem elementos no Grupo B")
