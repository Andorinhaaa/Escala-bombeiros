"""
seed.py — Popula a base de dados com dados de exemplo para teste
Executar: python seed.py (a partir da pasta do projeto)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.database import init_db, get_connection
from core.bombeiros import criar_bombeiro, set_qualificacoes, set_funcoes, listar_hierarquias

def seed():
    init_db()
    hier = listar_hierarquias()
    hier_map = {h["nome"]: h["id"] for h in hier}

    bombeiros_exemplo = [
        # (nome, nº, estado, piquete, hierarquia, ordem, qualificacoes, funcoes)
        ("António Silva", "BS001", "ativo", "A", "Subchefe de 1.ª", 10,
         ["TAS", "TAT", "Condutor de Ligeiros", "Condutor de 1.ª Linha", "Condutor de Ambulância 01"],
         ["Chefe de Linha", "TAS", "TAT", "Condutor"]),

        ("Manuel Costa", "BS002", "ativo", "A", "Subchefe de 1.ª", 9,
         ["TAS", "Condutor de Ligeiros", "Condutor de 1.ª Linha"],
         ["Chefe de Linha", "TAS", "Condutor"]),

        ("Carlos Ferreira", "BS003", "ativo", "A", "Subchefe de 2.ª", 5,
         ["TAS", "Condutor de Ligeiros"],
         ["Elemento", "TAS"]),

        ("João Rodrigues", "BS004", "ativo", "A", "Bombeiro Sapador", 1,
         ["TAS", "Condutor de Ligeiros", "Condutor de 2.ª Linha"],
         ["Elemento", "TAS", "Condutor"]),

        ("Pedro Oliveira", "BS005", "ativo", "A", "Bombeiro Sapador", 2,
         ["TAS"],
         ["Elemento", "TAS"]),

        ("Rui Mendes", "BS006", "ativo", "A", "Bombeiro Sapador", 3,
         ["Condutor de Pesados"],
         ["Elemento", "Condutor"]),

        ("Miguel Santos", "BS007", "ativo", "B", "Subchefe de 1.ª", 8,
         ["TAS", "TAT", "Condutor de 2.ª Linha", "Condutor de Ambulância 01", "Condutor de Ligeiros"],
         ["Chefe de Linha", "TAS", "TAT", "Condutor"]),

        ("Luís Alves", "BS008", "ativo", "B", "Subchefe de 1.ª", 7,
         ["TAS", "Condutor de Ligeiros", "Condutor de 2.ª Linha"],
         ["Chefe de Linha", "TAS", "Condutor"]),

        ("Nuno Pereira", "BS009", "ativo", "B", "Subchefe de 2.ª", 4,
         ["TAS", "Condutor de Ambulância 02", "Condutor de Ligeiros"],
         ["Elemento", "TAS", "Condutor"]),

        ("Ricardo Gomes", "BS010", "ativo", "B", "Bombeiro Sapador", 2,
         ["TAS", "Condutor de Ambulância 02"],
         ["Elemento", "TAS"]),

        ("Tiago Lopes", "BS011", "ativo", "B", "Bombeiro Sapador", 1,
         ["Condutor de Pesados", "Condutor de Ligeiros"],
         ["Elemento", "Condutor"]),

        ("Filipe Marques", "BS012", "ativo", "B", "Bombeiro Sapador", 3,
         ["TAS"],
         ["Elemento", "TAS"]),

        ("Hugo Sousa", "BS013", "ativo", "A", "Chefe de Secção", 11,
         ["TAS", "TAT", "Condutor de Ligeiros", "Condutor de 1.ª Linha", "Condutor de Pesados"],
         ["Chefe de Linha", "TAS", "TAT", "Condutor"]),

        ("André Faria", "BS014", "ativo", "B", "Chefe de Turno", 12,
         ["TAS", "TAT", "Condutor de 2.ª Linha", "Condutor de Ambulância 01"],
         ["Chefe de Linha", "TAS", "TAT"]),
    ]

    conn = get_connection()
    for (nome, num, estado, piquete, hier_nome, ordem, quals, funcs) in bombeiros_exemplo:
        existing = conn.execute("SELECT id FROM bombeiros WHERE numero_mecanografico = ?", (num,)).fetchone()
        if existing:
            print(f"Já existe: {nome}")
            continue
        hier_id = hier_map.get(hier_nome, hier_map.get("Bombeiro Sapador"))
        bid = criar_bombeiro(nome, num, estado, piquete, hier_id, ordem, None)
        set_qualificacoes(bid, quals)
        set_funcoes(bid, funcs)
        print(f"✅ Criado: {nome} ({hier_nome}, Piquete {piquete})")
    conn.close()
    print("\n🚒 Seed concluído com sucesso!")


if __name__ == "__main__":
    seed()
