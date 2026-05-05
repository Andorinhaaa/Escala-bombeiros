"""
validacao.py — Validação das escalas geradas ou manuais
"""

from .database import get_connection, get_regra
from .bombeiros import get_qualificacoes, listar_bombeiros


def validar_escala(escala_id):
    """
    Valida uma escala e devolve:
    - preenchidas: funções preenchidas
    - em_falta: funções em falta
    - acumulacoes: bombeiros com acumulações
    - regras_cumpridas: lista de regras OK
    - regras_nao_cumpridas: lista de regras falhadas
    - avisos: avisos operacionais
    - sugestoes: sugestões de correção
    """
    conn = get_connection()
    escala = conn.execute("SELECT * FROM escalas WHERE id = ?", (escala_id,)).fetchone()
    if not escala:
        conn.close()
        return None

    funcoes = conn.execute(
        """SELECT ef.*, b.nome, h.nome as hierarquia_nome, h.ordem as hierarquia_ordem, h.pode_ser_chefe
           FROM escala_funcoes ef
           JOIN bombeiros b ON ef.bombeiro_id = b.id
           LEFT JOIN hierarquias h ON b.hierarquia_id = h.id
           WHERE ef.escala_id = ?""",
        (escala_id,),
    ).fetchall()
    conn.close()

    funcoes = [dict(f) for f in funcoes]

    # Estrutura esperada
    estrutura_esperada = {
        "1a_linha": {
            "chefe": 1,
            "tas": 1,
            "elementos": int(get_regra("elementos_1a_linha", "3")),
            "condutor": 1,
        },
        "2a_linha": {
            "chefe": 1,
            "tas": 1,
            "elementos": int(get_regra("elementos_2a_linha", "3")),
            "condutor": 1,
        },
        "ambulancia_01": {"tas": 1, "condutor_tat": 1},
        "ambulancia_02": {"tas": 2},
        "outros_servicos": {"condutor_pesados": 1, "elemento": 1},
    }

    preenchidas = []
    em_falta = []
    regras_cumpridas = []
    regras_nao_cumpridas = []
    avisos = []
    sugestoes = []

    # Contar preenchimento
    contagem = {}
    for f in funcoes:
        k = (f["linha"], f["funcao"])
        contagem[k] = contagem.get(k, 0) + 1

    for linha, funcs in estrutura_esperada.items():
        for funcao, qtd_esperada in funcs.items():
            qtd_real = contagem.get((linha, funcao), 0)
            nome_amig = f"{linha.replace('_', ' ').title()} — {funcao.replace('_', ' ').title()}"
            if qtd_real >= qtd_esperada:
                preenchidas.append(f"✅ {nome_amig}: {qtd_real}/{qtd_esperada}")
            else:
                em_falta.append(f"❌ {nome_amig}: {qtd_real}/{qtd_esperada} (falta {qtd_esperada - qtd_real})")

    # Acumulações
    bid_count = {}
    for f in funcoes:
        bid = f["bombeiro_id"]
        if bid not in bid_count:
            bid_count[bid] = []
        bid_count[bid].append(f"{f['linha']} / {f['funcao']}")

    acumulacoes = []
    for bid, servicos in bid_count.items():
        if len(servicos) > 1:
            nome = next((f["nome"] for f in funcoes if f["bombeiro_id"] == bid), str(bid))
            acumulacoes.append(f"🔁 {nome}: {' + '.join(servicos)}")

    # Regra: chefes devem ter hierarquia suficiente
    hierarquia_min = int(get_regra("hierarquia_minima_chefe", "3"))
    chefes = [f for f in funcoes if f["funcao"] == "chefe"]
    for chefe in chefes:
        ordem = chefe.get("hierarquia_ordem", 0) or 0
        if ordem >= hierarquia_min or chefe.get("pode_ser_chefe", 0):
            regras_cumpridas.append(f"✅ Chefe {chefe['linha'].replace('_', ' ')}: {chefe['nome']} ({chefe.get('hierarquia_nome', '?')}) — hierarquia válida.")
        else:
            regras_nao_cumpridas.append(f"❌ Chefe {chefe['linha'].replace('_', ' ')}: {chefe['nome']} não tem hierarquia suficiente.")
            sugestoes.append(f"Substituir chefe em {chefe['linha']} por alguém com ordem ≥ {hierarquia_min}.")

    # Regra: TAS nas ambulâncias
    tas_amb01 = [f for f in funcoes if f["linha"] == "ambulancia_01" and f["funcao"] == "tas"]
    if tas_amb01:
        qts = get_qualificacoes(tas_amb01[0]["bombeiro_id"])
        if "TAS" in qts:
            regras_cumpridas.append(f"✅ TAS da Ambulância 01: {tas_amb01[0]['nome']} qualificado.")
        else:
            regras_nao_cumpridas.append(f"❌ TAS da Ambulância 01: {tas_amb01[0]['nome']} NÃO tem qualificação TAS.")

    # Regra: condutor Ambulância 01 deve ser TAT e condutor da 2.ª linha
    cond_amb01 = [f for f in funcoes if f["linha"] == "ambulancia_01" and f["funcao"] == "condutor_tat"]
    cond_2a = set(f["bombeiro_id"] for f in funcoes if f["linha"] == "2a_linha" and f["funcao"] == "condutor")

    for c in cond_amb01:
        qts = get_qualificacoes(c["bombeiro_id"])
        if "TAT" not in qts:
            regras_nao_cumpridas.append(f"❌ Condutor da Ambulância 01 ({c['nome']}) não tem qualificação TAT.")
        if "Condutor de Ambulância 01" not in qts:
            avisos.append(f"⚠️ Condutor da Ambulância 01 ({c['nome']}) sem qualificação específica.")
        if c["bombeiro_id"] in cond_2a:
            regras_cumpridas.append(f"✅ Condutor da Ambulância 01 ({c['nome']}) é também condutor da 2.ª linha.")
        else:
            avisos.append(f"⚠️ Condutor da Ambulância 01 ({c['nome']}) não está como condutor da 2.ª linha.")
            sugestoes.append(f"Mover {c['nome']} para condutor da 2.ª linha ou usar alguém que esteja em ambos.")

    # Regra: Ambulância 02 deve ter 2 TAS
    tas_amb02 = [f for f in funcoes if f["linha"] == "ambulancia_02" and f["funcao"] == "tas"]
    if len(tas_amb02) >= 2:
        regras_cumpridas.append("✅ Ambulância 02 com 2 TAS preenchidos.")
    else:
        regras_nao_cumpridas.append(f"❌ Ambulância 02 tem apenas {len(tas_amb02)} TAS (necessário 2).")
        sugestoes.append("Atribuir mais um TAS qualificado à Ambulância 02.")

    # Acumulações permitidas
    acum_2a_amb01 = get_regra("acumulacao_2a_amb01", "1") == "1"
    for bid, servicos in bid_count.items():
        linhas = set(s.split(" / ")[0] for s in servicos)
        if "2a_linha" in linhas and "ambulancia_01" in linhas:
            if acum_2a_amb01:
                regras_cumpridas.append(f"✅ Acumulação 2.ª linha + Ambulância 01 validada.")
            else:
                regras_nao_cumpridas.append(f"❌ Acumulação 2.ª linha + Ambulância 01 não está permitida.")

    return {
        "preenchidas": preenchidas,
        "em_falta": em_falta,
        "acumulacoes": acumulacoes,
        "regras_cumpridas": regras_cumpridas,
        "regras_nao_cumpridas": regras_nao_cumpridas,
        "avisos": avisos,
        "sugestoes": sugestoes,
    }
