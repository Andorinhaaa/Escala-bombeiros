"""
bombeiros.py — CRUD de bombeiros, qualificações, funções e indisponibilidades
"""

from .database import get_connection
from datetime import datetime


QUALIFICACOES_DISPONIVEIS = [
    "TAS",
    "TAT",
    "Condutor de Ligeiros",
    "Condutor de Pesados",
    "Condutor de Ambulância 01",
    "Condutor de Ambulância 02",
    "Condutor de 1.ª Linha",
    "Condutor de 2.ª Linha",
]

FUNCOES_DISPONIVEIS = [
    "Chefe de Linha",
    "Elemento",
    "Condutor",
    "TAS",
    "TAT",
    "Bombeiro do Dia",
]


def listar_bombeiros(apenas_ativos=True):
    conn = get_connection()
    query = """
        SELECT b.*, h.nome as hierarquia_nome, h.ordem as hierarquia_ordem, h.pode_ser_chefe
        FROM bombeiros b
        LEFT JOIN hierarquias h ON b.hierarquia_id = h.id
    """
    if apenas_ativos:
        query += " WHERE b.estado = 'ativo'"
    query += " ORDER BY h.ordem DESC, b.nome"
    rows = conn.execute(query).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_bombeiro(bid):
    conn = get_connection()
    row = conn.execute(
        """SELECT b.*, h.nome as hierarquia_nome, h.ordem as hierarquia_ordem, h.pode_ser_chefe
           FROM bombeiros b LEFT JOIN hierarquias h ON b.hierarquia_id = h.id
           WHERE b.id = ?""",
        (bid,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def criar_bombeiro(nome, numero, estado, piquete, hierarquia_id, ordem_hierarquica, observacoes):
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        """INSERT INTO bombeiros (nome, numero_mecanografico, estado, piquete, hierarquia_id, ordem_hierarquica, observacoes)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (nome, numero, estado, piquete, hierarquia_id, ordem_hierarquica, observacoes),
    )
    bid = c.lastrowid
    conn.commit()
    conn.close()
    return bid


def atualizar_bombeiro(bid, nome, numero, estado, piquete, hierarquia_id, ordem_hierarquica, observacoes):
    conn = get_connection()
    conn.execute(
        """UPDATE bombeiros SET nome=?, numero_mecanografico=?, estado=?, piquete=?,
           hierarquia_id=?, ordem_hierarquica=?, observacoes=? WHERE id=?""",
        (nome, numero, estado, piquete, hierarquia_id, ordem_hierarquica, observacoes, bid),
    )
    conn.commit()
    conn.close()


def eliminar_bombeiro(bid):
    conn = get_connection()
    conn.execute("DELETE FROM bombeiros WHERE id = ?", (bid,))
    conn.commit()
    conn.close()


# --- Qualificações ---

def get_qualificacoes(bombeiro_id):
    conn = get_connection()
    rows = conn.execute("SELECT tipo FROM qualificacoes WHERE bombeiro_id = ?", (bombeiro_id,)).fetchall()
    conn.close()
    return [r["tipo"] for r in rows]


def set_qualificacoes(bombeiro_id, tipos):
    conn = get_connection()
    conn.execute("DELETE FROM qualificacoes WHERE bombeiro_id = ?", (bombeiro_id,))
    for t in tipos:
        conn.execute("INSERT INTO qualificacoes (bombeiro_id, tipo) VALUES (?, ?)", (bombeiro_id, t))
    conn.commit()
    conn.close()


def tem_qualificacao(bombeiro_id, tipo):
    conn = get_connection()
    row = conn.execute(
        "SELECT id FROM qualificacoes WHERE bombeiro_id = ? AND tipo = ?", (bombeiro_id, tipo)
    ).fetchone()
    conn.close()
    return row is not None


# --- Funções ---

def get_funcoes(bombeiro_id):
    conn = get_connection()
    rows = conn.execute("SELECT nome FROM funcoes WHERE bombeiro_id = ?", (bombeiro_id,)).fetchall()
    conn.close()
    return [r["nome"] for r in rows]


def set_funcoes(bombeiro_id, nomes):
    conn = get_connection()
    conn.execute("DELETE FROM funcoes WHERE bombeiro_id = ?", (bombeiro_id,))
    for n in nomes:
        conn.execute("INSERT INTO funcoes (bombeiro_id, nome) VALUES (?, ?)", (bombeiro_id, n))
    conn.commit()
    conn.close()


# --- Indisponibilidades ---

def get_indisponibilidades(bombeiro_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM indisponibilidades WHERE bombeiro_id = ? ORDER BY data_inicio",
        (bombeiro_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def adicionar_indisponibilidade(bombeiro_id, data_inicio, data_fim, motivo):
    conn = get_connection()
    conn.execute(
        "INSERT INTO indisponibilidades (bombeiro_id, data_inicio, data_fim, motivo) VALUES (?, ?, ?, ?)",
        (bombeiro_id, str(data_inicio), str(data_fim), motivo),
    )
    conn.commit()
    conn.close()


def remover_indisponibilidade(ind_id):
    conn = get_connection()
    conn.execute("DELETE FROM indisponibilidades WHERE id = ?", (ind_id,))
    conn.commit()
    conn.close()


def esta_disponivel(bombeiro_id, data):
    """Verifica se o bombeiro está disponível numa data."""
    data_str = str(data)
    conn = get_connection()
    row = conn.execute(
        "SELECT id FROM indisponibilidades WHERE bombeiro_id = ? AND date(data_inicio) <= date(?) AND date(data_fim) >= date(?)",
        (bombeiro_id, data_str, data_str),
    ).fetchone()
    conn.close()
    return row is None


# --- Hierarquias ---

def listar_hierarquias():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM hierarquias ORDER BY ordem").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def criar_hierarquia(nome, ordem, pode_ser_chefe):
    conn = get_connection()
    conn.execute(
        "INSERT INTO hierarquias (nome, ordem, pode_ser_chefe) VALUES (?, ?, ?)",
        (nome, ordem, int(pode_ser_chefe)),
    )
    conn.commit()
    conn.close()


def atualizar_hierarquia(hid, nome, ordem, pode_ser_chefe):
    conn = get_connection()
    conn.execute(
        "UPDATE hierarquias SET nome=?, ordem=?, pode_ser_chefe=? WHERE id=?",
        (nome, ordem, int(pode_ser_chefe), hid),
    )
    conn.commit()
    conn.close()


def eliminar_hierarquia(hid):
    conn = get_connection()
    conn.execute("DELETE FROM hierarquias WHERE id = ?", (hid,))
    conn.commit()
    conn.close()


# --- Estatísticas ---

def get_estatisticas(bombeiro_id):
    conn = get_connection()
    stats = {}

    total = conn.execute(
        "SELECT COUNT(*) as c FROM historico_funcoes WHERE bombeiro_id = ?", (bombeiro_id,)
    ).fetchone()["c"]
    stats["total_servicos"] = total

    dia = conn.execute(
        "SELECT COUNT(*) as c FROM historico_funcoes WHERE bombeiro_id = ? AND turno = 'dia'", (bombeiro_id,)
    ).fetchone()["c"]
    stats["turnos_dia"] = dia
    stats["turnos_noite"] = total - dia

    funcoes = conn.execute(
        "SELECT linha, funcao, COUNT(*) as c FROM historico_funcoes WHERE bombeiro_id = ? GROUP BY linha, funcao",
        (bombeiro_id,),
    ).fetchall()
    stats["por_funcao"] = [dict(f) for f in funcoes]

    prevencoes = conn.execute(
        "SELECT COUNT(*) as c FROM prevencoes WHERE bombeiro_id = ?", (bombeiro_id,)
    ).fetchone()["c"]
    stats["prevencoes"] = prevencoes

    bd = conn.execute(
        "SELECT COUNT(*) as c FROM bombeiro_dia_rotacao WHERE bombeiro_id = ?", (bombeiro_id,)
    ).fetchone()["c"]
    stats["bombeiro_dia"] = bd

    conn.close()
    return stats
