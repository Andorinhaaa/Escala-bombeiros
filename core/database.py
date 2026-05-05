"""
database.py — Inicialização e gestão da base de dados SQLite
"""

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "bombeiros.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Cria todas as tabelas se não existirem e insere dados iniciais."""
    conn = get_connection()
    c = conn.cursor()

    # --- Hierarquias ---
    c.execute("""
        CREATE TABLE IF NOT EXISTS hierarquias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL UNIQUE,
            ordem INTEGER NOT NULL,
            pode_ser_chefe INTEGER NOT NULL DEFAULT 0
        )
    """)

    # --- Bombeiros ---
    c.execute("""
        CREATE TABLE IF NOT EXISTS bombeiros (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            numero_mecanografico TEXT NOT NULL UNIQUE,
            estado TEXT NOT NULL DEFAULT 'ativo',
            piquete TEXT,
            hierarquia_id INTEGER,
            ordem_hierarquica INTEGER DEFAULT 0,
            observacoes TEXT,
            FOREIGN KEY (hierarquia_id) REFERENCES hierarquias(id)
        )
    """)

    # --- Qualificações ---
    c.execute("""
        CREATE TABLE IF NOT EXISTS qualificacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bombeiro_id INTEGER NOT NULL,
            tipo TEXT NOT NULL,
            FOREIGN KEY (bombeiro_id) REFERENCES bombeiros(id) ON DELETE CASCADE
        )
    """)

    # --- Funções ---
    c.execute("""
        CREATE TABLE IF NOT EXISTS funcoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bombeiro_id INTEGER NOT NULL,
            nome TEXT NOT NULL,
            FOREIGN KEY (bombeiro_id) REFERENCES bombeiros(id) ON DELETE CASCADE
        )
    """)

    # --- Indisponibilidades ---
    c.execute("""
        CREATE TABLE IF NOT EXISTS indisponibilidades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bombeiro_id INTEGER NOT NULL,
            data_inicio TEXT NOT NULL,
            data_fim TEXT NOT NULL,
            motivo TEXT,
            FOREIGN KEY (bombeiro_id) REFERENCES bombeiros(id) ON DELETE CASCADE
        )
    """)

    # --- Escalas ---
    c.execute("""
        CREATE TABLE IF NOT EXISTS escalas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            turno TEXT NOT NULL,
            estado TEXT NOT NULL DEFAULT 'rascunho',
            gerado_automaticamente INTEGER DEFAULT 0,
            criado_em TEXT,
            atualizado_em TEXT
        )
    """)

    # --- Escala Funções ---
    c.execute("""
        CREATE TABLE IF NOT EXISTS escala_funcoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            escala_id INTEGER NOT NULL,
            bombeiro_id INTEGER NOT NULL,
            linha TEXT NOT NULL,
            funcao TEXT NOT NULL,
            acumulacao INTEGER DEFAULT 0,
            justificacao TEXT,
            FOREIGN KEY (escala_id) REFERENCES escalas(id) ON DELETE CASCADE,
            FOREIGN KEY (bombeiro_id) REFERENCES bombeiros(id)
        )
    """)

    # --- Histórico de funções ---
    c.execute("""
        CREATE TABLE IF NOT EXISTS historico_funcoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bombeiro_id INTEGER NOT NULL,
            escala_id INTEGER NOT NULL,
            linha TEXT NOT NULL,
            funcao TEXT NOT NULL,
            data TEXT NOT NULL,
            turno TEXT NOT NULL,
            FOREIGN KEY (bombeiro_id) REFERENCES bombeiros(id),
            FOREIGN KEY (escala_id) REFERENCES escalas(id)
        )
    """)

    # --- Prevenções ---
    c.execute("""
        CREATE TABLE IF NOT EXISTS prevencoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bombeiro_id INTEGER NOT NULL,
            data TEXT NOT NULL,
            turno TEXT NOT NULL,
            carro TEXT,
            FOREIGN KEY (bombeiro_id) REFERENCES bombeiros(id)
        )
    """)

    # --- Alterações manuais ---
    c.execute("""
        CREATE TABLE IF NOT EXISTS alteracoes_manuais (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            escala_id INTEGER NOT NULL,
            utilizador TEXT,
            descricao TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            FOREIGN KEY (escala_id) REFERENCES escalas(id)
        )
    """)

    # --- Regras configuráveis ---
    c.execute("""
        CREATE TABLE IF NOT EXISTS regras (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chave TEXT NOT NULL UNIQUE,
            valor TEXT NOT NULL,
            descricao TEXT,
            tipo TEXT DEFAULT 'texto'
        )
    """)

    # --- Bombeiro do Dia (rotação) ---
    c.execute("""
        CREATE TABLE IF NOT EXISTS bombeiro_dia_rotacao (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bombeiro_id INTEGER NOT NULL,
            data TEXT NOT NULL,
            turno TEXT NOT NULL,
            FOREIGN KEY (bombeiro_id) REFERENCES bombeiros(id)
        )
    """)

    conn.commit()

    # Inserir hierarquias padrão
    hierarquias_padrao = [
        ("Bombeiro Sapador", 1, 0),
        ("Subchefe de 2.ª", 2, 0),
        ("Subchefe de 1.ª", 3, 1),
        ("Chefe de Secção", 4, 1),
        ("Chefe de Turno", 5, 1),
        ("Chefe", 6, 1),
    ]
    for h in hierarquias_padrao:
        c.execute(
            "INSERT OR IGNORE INTO hierarquias (nome, ordem, pode_ser_chefe) VALUES (?, ?, ?)",
            h,
        )

    # Inserir regras padrão
    regras_padrao = [
        ("elementos_1a_linha", "3", "Número de elementos na 1.ª linha", "inteiro"),
        ("elementos_2a_linha", "3", "Número de elementos na 2.ª linha", "inteiro"),
        ("hierarquia_minima_chefe", "3", "Ordem mínima para chefe de linha (ID da hierarquia)", "inteiro"),
        ("peso_equilibrio_dia_noite", "1.0", "Peso do equilíbrio dia/noite", "decimal"),
        ("peso_repeticao_funcoes", "1.0", "Peso da penalização por repetição de funções", "decimal"),
        ("peso_manutencao_grupos", "0.8", "Peso da manutenção dos grupos", "decimal"),
        ("acumulacao_2a_amb01", "1", "Permite acumular 2.ª linha com Ambulância 01", "booleano"),
        ("acumulacao_2a_outros", "1", "Permite acumular 2.ª linha com Outros Serviços", "booleano"),
        ("criterio_bombeiro_dia", "hierarquia_ascendente", "Critério para Bombeiro do Dia", "texto"),
    ]
    for r in regras_padrao:
        c.execute(
            "INSERT OR IGNORE INTO regras (chave, valor, descricao, tipo) VALUES (?, ?, ?, ?)",
            r,
        )

    conn.commit()
    conn.close()


def get_regra(chave, default=None):
    conn = get_connection()
    row = conn.execute("SELECT valor FROM regras WHERE chave = ?", (chave,)).fetchone()
    conn.close()
    return row["valor"] if row else default


def set_regra(chave, valor):
    conn = get_connection()
    conn.execute("UPDATE regras SET valor = ? WHERE chave = ?", (str(valor), chave))
    conn.commit()
    conn.close()
