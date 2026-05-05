from .database import init_db, get_connection, get_regra, set_regra
from .bombeiros import (
    listar_bombeiros, get_bombeiro, criar_bombeiro, atualizar_bombeiro, eliminar_bombeiro,
    get_qualificacoes, set_qualificacoes, get_funcoes, set_funcoes,
    get_indisponibilidades, adicionar_indisponibilidade, remover_indisponibilidade,
    esta_disponivel, listar_hierarquias, criar_hierarquia, atualizar_hierarquia, eliminar_hierarquia,
    get_estatisticas, QUALIFICACOES_DISPONIVEIS, FUNCOES_DISPONIVEIS,
)
from .gerador import gerar_escala, guardar_escala, criar_escala_db, get_escala, listar_escalas
from .validacao import validar_escala
