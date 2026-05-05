"""
gerador.py — Algoritmo de geração automática de escalas
"""

from .database import get_connection, get_regra
from .bombeiros import (
    listar_bombeiros, get_qualificacoes, esta_disponivel,
    tem_qualificacao
)
from datetime import datetime, date
import random


LINHAS = {
    "1a_linha": {
        "chefe": 1,
        "tas": 1,
        "elementos": 3,
        "condutor": 1,
    },
    "2a_linha": {
        "chefe": 1,
        "tas": 1,
        "elementos": 3,
        "condutor": 1,
    },
    "ambulancia_01": {
        "tas": 1,
        "condutor_tat": 1,
    },
    "ambulancia_02": {
        "tas": 2,
    },
    "outros_servicos": {
        "condutor_pesados": 1,
        "elemento": 1,
    },
}


def get_contagens_funcoes():
    """Retorna um dict {bombeiro_id: {funcao: count}} para equilíbrio."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT bombeiro_id, linha, funcao, COUNT(*) as c FROM historico_funcoes GROUP BY bombeiro_id, linha, funcao"
    ).fetchall()
    conn.close()
    contagens = {}
    for r in rows:
        bid = r["bombeiro_id"]
        chave = f"{r['linha']}_{r['funcao']}"
        if bid not in contagens:
            contagens[bid] = {}
        contagens[bid][chave] = r["c"]
    return contagens


def score_bombeiro(bid, chave_funcao, contagens, turnos_dia, turno_atual):
    """Calcula score de prioridade: menor count = maior prioridade."""
    peso_repeticao = float(get_regra("peso_repeticao_funcoes", "1.0"))
    peso_dia_noite = float(get_regra("peso_equilibrio_dia_noite", "1.0"))

    count_funcao = contagens.get(bid, {}).get(chave_funcao, 0)
    score = count_funcao * peso_repeticao

    # Equilíbrio dia/noite
    dias = turnos_dia.get(bid, 0)
    if turno_atual == "dia" and dias > 5:
        score += 2 * peso_dia_noite
    elif turno_atual == "noite" and dias < 2:
        score += 2 * peso_dia_noite

    return score


def get_turnos_dia():
    conn = get_connection()
    rows = conn.execute(
        "SELECT bombeiro_id, COUNT(*) as c FROM historico_funcoes WHERE turno='dia' GROUP BY bombeiro_id"
    ).fetchall()
    conn.close()
    return {r["bombeiro_id"]: r["c"] for r in rows}


def bombeiro_ja_em_escala(bid, atribuicoes):
    """Verifica se bombeiro já está atribuído sem acumulação."""
    for linha, funcoes in atribuicoes.items():
        for funcao, bids in funcoes.items():
            if bid in bids:
                return True
    return False


def pode_acumular(bid, linha_nova, atribuicoes):
    """Verifica se acumulação é permitida."""
    linhas_atuais = [l for l, fs in atribuicoes.items() for f, bids in fs.items() if bid in bids]
    if not linhas_atuais:
        return True

    acum_2a_amb01 = get_regra("acumulacao_2a_amb01", "1") == "1"
    acum_2a_outros = get_regra("acumulacao_2a_outros", "1") == "1"

    for l in linhas_atuais:
        if l == "2a_linha" and linha_nova == "ambulancia_01" and acum_2a_amb01:
            return True
        if l == "ambulancia_01" and linha_nova == "2a_linha" and acum_2a_amb01:
            return True
        if l == "2a_linha" and linha_nova == "outros_servicos" and acum_2a_outros:
            return True
        if l == "outros_servicos" and linha_nova == "2a_linha" and acum_2a_outros:
            return True

    return False


def selecionar_bombeiro(candidatos, chave_funcao, contagens, turnos_dia, turno, excluir=None):
    """Seleciona o bombeiro com menor score (mais equilíbrio)."""
    if excluir is None:
        excluir = []
    disponiveis = [b for b in candidatos if b["id"] not in excluir]
    if not disponiveis:
        return None
    disponiveis.sort(key=lambda b: score_bombeiro(b["id"], chave_funcao, contagens, turnos_dia, turno))
    return disponiveis[0]


def gerar_escala(data, turno):
    """
    Gera a escala automaticamente para data/turno.
    Retorna (atribuicoes, alertas, erros)
    """
    data_str = str(data) if not isinstance(data, str) else data
    alertas = []
    erros = []

    # Carregar todos os bombeiros ativos
    todos = listar_bombeiros(apenas_ativos=True)
    # Filtrar disponíveis
    disponiveis = [b for b in todos if esta_disponivel(b["id"], data_str)]

    contagens = get_contagens_funcoes()
    turnos_dia = get_turnos_dia()

    # Agrupar por piquete
    piquete_a = [b for b in disponiveis if b.get("piquete") == "A"]
    piquete_b = [b for b in disponiveis if b.get("piquete") == "B"]
    sem_piquete = [b for b in disponiveis if b.get("piquete") not in ("A", "B")]

    atribuicoes = {
        "1a_linha": {"chefe": [], "tas": [], "elementos": [], "condutor": []},
        "2a_linha": {"chefe": [], "tas": [], "elementos": [], "condutor": []},
        "ambulancia_01": {"tas": [], "condutor_tat": []},
        "ambulancia_02": {"tas": []},
        "outros_servicos": {"condutor_pesados": [], "elemento": []},
        "bombeiro_dia": {"bombeiro": []},
    }

    usados = set()

    hierarquia_min_chefe = int(get_regra("hierarquia_minima_chefe", "3"))

    # Candidatos a chefe
    chefes_candidatos = [b for b in disponiveis if b.get("hierarquia_ordem", 0) >= hierarquia_min_chefe or b.get("pode_ser_chefe", 0)]

    # Candidatos com qualificação TAS
    tas_candidatos = [b for b in disponiveis if tem_qualificacao(b["id"], "TAS")]

    # --- 1. Chefe da 1.ª Linha ---
    candidatos_1a = chefes_candidatos + [b for b in piquete_a if b not in chefes_candidatos]
    chefe_1a = selecionar_bombeiro(
        [b for b in chefes_candidatos if b["id"] not in usados],
        "1a_linha_chefe", contagens, turnos_dia, turno
    )
    if chefe_1a:
        atribuicoes["1a_linha"]["chefe"].append(chefe_1a["id"])
        usados.add(chefe_1a["id"])
    else:
        erros.append("❌ Não foi possível atribuir chefe à 1.ª linha.")

    # --- 2. Chefe da 2.ª Linha ---
    chefe_2a = selecionar_bombeiro(
        [b for b in chefes_candidatos if b["id"] not in usados],
        "2a_linha_chefe", contagens, turnos_dia, turno
    )
    if chefe_2a:
        atribuicoes["2a_linha"]["chefe"].append(chefe_2a["id"])
        usados.add(chefe_2a["id"])
    else:
        erros.append("❌ Não foi possível atribuir chefe à 2.ª linha.")

    # --- 3. Condutores das linhas ---
    condutores_1a_cands = [b for b in disponiveis if tem_qualificacao(b["id"], "Condutor de 1.ª Linha") and b["id"] not in usados]
    condutor_1a = selecionar_bombeiro(condutores_1a_cands, "1a_linha_condutor", contagens, turnos_dia, turno)
    if condutor_1a:
        atribuicoes["1a_linha"]["condutor"].append(condutor_1a["id"])
        usados.add(condutor_1a["id"])
    else:
        # Tentar com condutor de ligeiros
        condutores_lig = [b for b in disponiveis if tem_qualificacao(b["id"], "Condutor de Ligeiros") and b["id"] not in usados]
        condutor_1a = selecionar_bombeiro(condutores_lig, "1a_linha_condutor", contagens, turnos_dia, turno)
        if condutor_1a:
            atribuicoes["1a_linha"]["condutor"].append(condutor_1a["id"])
            usados.add(condutor_1a["id"])
            alertas.append("⚠️ Condutor da 1.ª linha sem qualificação específica de linha.")
        else:
            erros.append("❌ Não foi possível atribuir condutor à 1.ª linha.")

    condutores_2a_cands = [b for b in disponiveis if tem_qualificacao(b["id"], "Condutor de 2.ª Linha") and b["id"] not in usados]
    condutor_2a = selecionar_bombeiro(condutores_2a_cands, "2a_linha_condutor", contagens, turnos_dia, turno)
    if condutor_2a:
        atribuicoes["2a_linha"]["condutor"].append(condutor_2a["id"])
        usados.add(condutor_2a["id"])
    else:
        condutores_lig = [b for b in disponiveis if tem_qualificacao(b["id"], "Condutor de Ligeiros") and b["id"] not in usados]
        condutor_2a_alt = selecionar_bombeiro(condutores_lig, "2a_linha_condutor", contagens, turnos_dia, turno)
        if condutor_2a_alt:
            atribuicoes["2a_linha"]["condutor"].append(condutor_2a_alt["id"])
            usados.add(condutor_2a_alt["id"])
            alertas.append("⚠️ Condutor da 2.ª linha sem qualificação específica de linha.")
        else:
            erros.append("❌ Não foi possível atribuir condutor à 2.ª linha.")

    # --- 4. TAS das linhas ---
    tas_disponiveis = [b for b in tas_candidatos if b["id"] not in usados]
    tas_1a = selecionar_bombeiro(tas_disponiveis, "1a_linha_tas", contagens, turnos_dia, turno)
    if tas_1a:
        atribuicoes["1a_linha"]["tas"].append(tas_1a["id"])
        usados.add(tas_1a["id"])
    else:
        erros.append("❌ Não foi possível atribuir TAS à 1.ª linha.")

    tas_disponiveis = [b for b in tas_candidatos if b["id"] not in usados]
    tas_2a = selecionar_bombeiro(tas_disponiveis, "2a_linha_tas", contagens, turnos_dia, turno)
    if tas_2a:
        atribuicoes["2a_linha"]["tas"].append(tas_2a["id"])
        usados.add(tas_2a["id"])
    else:
        erros.append("❌ Não foi possível atribuir TAS à 2.ª linha.")

    # --- 5. Elementos das linhas (equilibrar hierarquias) ---
    n_elem = int(get_regra("elementos_1a_linha", "3"))
    for _ in range(n_elem):
        cands = [b for b in disponiveis if b["id"] not in usados]
        elem = selecionar_bombeiro(cands, "1a_linha_elemento", contagens, turnos_dia, turno)
        if elem:
            atribuicoes["1a_linha"]["elementos"].append(elem["id"])
            usados.add(elem["id"])
        else:
            erros.append("❌ Elementos insuficientes para a 1.ª linha.")
            break

    n_elem_2a = int(get_regra("elementos_2a_linha", "3"))
    for _ in range(n_elem_2a):
        cands = [b for b in disponiveis if b["id"] not in usados]
        elem = selecionar_bombeiro(cands, "2a_linha_elemento", contagens, turnos_dia, turno)
        if elem:
            atribuicoes["2a_linha"]["elementos"].append(elem["id"])
            usados.add(elem["id"])
        else:
            erros.append("❌ Elementos insuficientes para a 2.ª linha.")
            break

    # --- 6. Ambulância 01 ---
    # TAS + TAT que é condutor; condutor deve ser também da 2.ª linha
    tat_amb01_cands = [b for b in disponiveis if tem_qualificacao(b["id"], "TAT") and tem_qualificacao(b["id"], "Condutor de Ambulância 01")]

    # Preferir alguém já na 2.ª linha para acumulação
    j2a = set(atribuicoes["2a_linha"]["chefe"] + atribuicoes["2a_linha"]["condutor"] +
               atribuicoes["2a_linha"]["tas"] + atribuicoes["2a_linha"]["elementos"])

    condutor_amb01 = None
    for b in tat_amb01_cands:
        if b["id"] in j2a:
            condutor_amb01 = b
            break
    if not condutor_amb01:
        condutor_amb01 = selecionar_bombeiro(
            [b for b in tat_amb01_cands if b["id"] not in usados or b["id"] in j2a],
            "ambulancia_01_condutor_tat", contagens, turnos_dia, turno
        )

    if condutor_amb01:
        if condutor_amb01["id"] not in j2a:
            usados.add(condutor_amb01["id"])
        atribuicoes["ambulancia_01"]["condutor_tat"].append(condutor_amb01["id"])
        if condutor_amb01["id"] not in j2a:
            alertas.append("⚠️ Condutor da Ambulância 01 não está na 2.ª linha (regra de acumulação não cumprida).")
        else:
            alertas.append("✅ Condutor da Ambulância 01 validado: também é condutor da 2.ª linha.")
    else:
        erros.append("❌ Não foi possível atribuir TAT/condutor à Ambulância 01.")

    # TAS da Ambulância 01
    tas_amb01 = [b for b in tas_candidatos if b["id"] not in usados]
    tas_a01 = selecionar_bombeiro(tas_amb01, "ambulancia_01_tas", contagens, turnos_dia, turno)
    if tas_a01:
        atribuicoes["ambulancia_01"]["tas"].append(tas_a01["id"])
        usados.add(tas_a01["id"])
    else:
        erros.append("❌ Não foi possível atribuir TAS à Ambulância 01.")

    # --- 7. Ambulância 02 ---
    cond_amb02_cands = [b for b in tas_candidatos if tem_qualificacao(b["id"], "Condutor de Ambulância 02") and b["id"] not in usados]
    condutor_amb02 = selecionar_bombeiro(cond_amb02_cands, "ambulancia_02_condutor", contagens, turnos_dia, turno)
    if condutor_amb02:
        atribuicoes["ambulancia_02"]["tas"].append(condutor_amb02["id"])
        usados.add(condutor_amb02["id"])
    else:
        erros.append("❌ Não foi possível atribuir TAS/condutor à Ambulância 02.")

    tas_amb02_cands = [b for b in tas_candidatos if b["id"] not in usados]
    tas_a02 = selecionar_bombeiro(tas_amb02_cands, "ambulancia_02_tas", contagens, turnos_dia, turno)
    if tas_a02:
        atribuicoes["ambulancia_02"]["tas"].append(tas_a02["id"])
        usados.add(tas_a02["id"])
    else:
        alertas.append("⚠️ Não foi possível atribuir 2.º TAS à Ambulância 02 sem repetir bombeiro sobrecarregado.")

    # --- 8. Outros Serviços ---
    pesados_cands = [b for b in disponiveis if tem_qualificacao(b["id"], "Condutor de Pesados") and b["id"] not in usados]
    cond_pesados = selecionar_bombeiro(pesados_cands, "outros_condutor_pesados", contagens, turnos_dia, turno)
    if cond_pesados:
        atribuicoes["outros_servicos"]["condutor_pesados"].append(cond_pesados["id"])
        usados.add(cond_pesados["id"])
    else:
        erros.append("❌ Não foi possível atribuir condutor de pesados aos Outros Serviços.")

    outros_elem_cands = [b for b in disponiveis if b["id"] not in usados]
    outro_elem = selecionar_bombeiro(outros_elem_cands, "outros_elemento", contagens, turnos_dia, turno)
    if outro_elem:
        atribuicoes["outros_servicos"]["elemento"].append(outro_elem["id"])
        usados.add(outro_elem["id"])
    else:
        alertas.append("⚠️ Não foi possível atribuir elemento aos Outros Serviços.")

    # --- 9. Bombeiro do Dia ---
    bd = _selecionar_bombeiro_dia(disponiveis, data_str, turno)
    if bd:
        atribuicoes["bombeiro_dia"]["bombeiro"].append(bd["id"])
        alertas.append(f"✅ Bombeiro do Dia: {bd['nome']} (rotação sequencial).")
    else:
        alertas.append("⚠️ Não foi possível determinar o Bombeiro do Dia.")

    # --- Validações finais ---
    if chefe_1a:
        alertas.append(f"✅ Chefe da 1.ª linha validado: {chefe_1a['hierarquia_nome']}.")
    if chefe_2a:
        alertas.append(f"✅ Chefe da 2.ª linha validado: {chefe_2a['hierarquia_nome']}.")

    return atribuicoes, alertas, erros


def _selecionar_bombeiro_dia(disponiveis, data_str, turno):
    """Seleciona o bombeiro do dia por rotação ascendente de hierarquia."""
    conn = get_connection()
    ultimo = conn.execute(
        "SELECT bombeiro_id FROM bombeiro_dia_rotacao ORDER BY id DESC LIMIT 1"
    ).fetchone()
    conn.close()

    # Ordenar por hierarquia ascendente (baixo para cima) e depois por id
    ordenados = sorted(disponiveis, key=lambda b: (b.get("hierarquia_ordem", 0), b["id"]))

    if not ordenados:
        return None

    if not ultimo:
        return ordenados[0]

    ultimo_id = ultimo["bombeiro_id"]
    ids = [b["id"] for b in ordenados]
    if ultimo_id in ids:
        idx = ids.index(ultimo_id)
        proximo_idx = (idx + 1) % len(ids)
    else:
        proximo_idx = 0

    return ordenados[proximo_idx]


def guardar_escala(escala_id, atribuicoes, turno, data_str):
    """Persiste a escala na base de dados."""
    conn = get_connection()
    conn.execute("DELETE FROM escala_funcoes WHERE escala_id = ?", (escala_id,))

    for linha, funcoes in atribuicoes.items():
        for funcao, bids in funcoes.items():
            for bid in bids:
                conn.execute(
                    "INSERT INTO escala_funcoes (escala_id, bombeiro_id, linha, funcao) VALUES (?, ?, ?, ?)",
                    (escala_id, bid, linha, funcao),
                )
                # Histórico
                conn.execute(
                    "INSERT INTO historico_funcoes (bombeiro_id, escala_id, linha, funcao, data, turno) VALUES (?, ?, ?, ?, ?, ?)",
                    (bid, escala_id, linha, funcao, data_str, turno),
                )

    # Bombeiro do Dia
    bd_ids = atribuicoes.get("bombeiro_dia", {}).get("bombeiro", [])
    for bid in bd_ids:
        conn.execute(
            "INSERT INTO bombeiro_dia_rotacao (bombeiro_id, data, turno) VALUES (?, ?, ?)",
            (bid, data_str, turno),
        )

    conn.execute(
        "UPDATE escalas SET estado='confirmada', atualizado_em=? WHERE id=?",
        (datetime.now().isoformat(), escala_id),
    )
    conn.commit()
    conn.close()


def criar_escala_db(data, turno, automatica=False):
    conn = get_connection()
    c = conn.cursor()
    now = datetime.now().isoformat()
    c.execute(
        "INSERT INTO escalas (data, turno, estado, gerado_automaticamente, criado_em, atualizado_em) VALUES (?, ?, 'rascunho', ?, ?, ?)",
        (str(data), turno, int(automatica), now, now),
    )
    eid = c.lastrowid
    conn.commit()
    conn.close()
    return eid


def get_escala(escala_id):
    conn = get_connection()
    escala = conn.execute("SELECT * FROM escalas WHERE id = ?", (escala_id,)).fetchone()
    if not escala:
        conn.close()
        return None, []
    funcoes = conn.execute(
        """SELECT ef.*, b.nome, b.numero_mecanografico
           FROM escala_funcoes ef JOIN bombeiros b ON ef.bombeiro_id = b.id
           WHERE ef.escala_id = ?""",
        (escala_id,),
    ).fetchall()
    conn.close()
    return dict(escala), [dict(f) for f in funcoes]


def listar_escalas():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM escalas ORDER BY data DESC, turno DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]
