# 🚒 Gestão de Escalas — Bombeiros Sapadores

Aplicação web completa para gestão e geração automática de escalas de serviço nos Bombeiros Sapadores.

---

## 📁 Estrutura do Projeto

```
bombeiros/
├── app.py                    # Ponto de entrada Streamlit
├── seed.py                   # Popular BD com dados de exemplo
├── requirements.txt
├── bombeiros.db              # Base de dados SQLite (gerada automaticamente)
├── core/
│   ├── __init__.py
│   ├── database.py           # Inicialização BD e regras configuráveis
│   ├── bombeiros.py          # CRUD de bombeiros, hierarquias, qualificações
│   ├── gerador.py            # Algoritmo de geração automática de escalas
│   └── validacao.py          # Validação de regras operacionais
└── pages/
    ├── dashboard.py          # Dashboard geral
    ├── gestao_bombeiros.py   # Gestão de perfis
    ├── gestao_hierarquias.py # Gestão de hierarquias
    ├── gestao_qualificacoes.py
    ├── escala_automatica.py  # Geração automática
    ├── escala_manual.py      # Criação/edição manual
    ├── validar_escala.py     # Validação de escalas
    ├── estatisticas.py       # Dashboard estatístico
    ├── historico.py          # Histórico de escalas e alterações
    └── configuracoes.py      # Regras configuráveis
```

---

## 🚀 Como Correr Localmente

### 1. Pré-requisitos

- Python 3.9 ou superior
- pip

### 2. Instalação

```bash
# Clonar / copiar o projeto
cd bombeiros

# Instalar dependências
pip install -r requirements.txt
```

### 3. Popular com dados de exemplo (opcional)

```bash
python seed.py
```

Isto cria 14 bombeiros de exemplo com hierarquias, qualificações e piquetes definidos.

### 4. Executar a aplicação

```bash
streamlit run app.py
```

A aplicação abre automaticamente em `http://localhost:8501`.

---

## 🗄️ Base de Dados

A base de dados SQLite é criada automaticamente em `bombeiros.db` na primeira execução.

### Tabelas principais

| Tabela | Descrição |
|--------|-----------|
| `bombeiros` | Perfis dos bombeiros |
| `hierarquias` | Categorias hierárquicas e permissões |
| `qualificacoes` | Qualificações por bombeiro |
| `funcoes` | Funções que cada bombeiro pode desempenhar |
| `escalas` | Cabeçalho das escalas (data, turno, estado) |
| `escala_funcoes` | Atribuições de cada escala |
| `indisponibilidades` | Períodos de indisponibilidade |
| `historico_funcoes` | Histórico para cálculo de equilíbrio |
| `prevencoes` | Registo de prevenções |
| `alteracoes_manuais` | Auditoria de edições manuais |
| `regras` | Regras configuráveis via interface |
| `bombeiro_dia_rotacao` | Histórico de rotação do Bombeiro do Dia |

---

## ⚙️ Algoritmo de Geração Automática

### Ordem de prioridade

1. Chefes de 1.ª e 2.ª linha (verifica hierarquia mínima)
2. Condutores das linhas (verifica qualificação)
3. TAS das linhas
4. Ambulância 01 (TAT + condutor com acumulação na 2.ª linha)
5. Ambulância 02 (2 TAS, um com condutor de amb02)
6. Outros Serviços (condutor de pesados + elemento)
7. Bombeiro do Dia (rotação sequencial ascendente)

### Critério de equilíbrio

Cada bombeiro recebe um **score** baseado em:
- Número de vezes que ocupou aquela função (menor = mais prioritário)
- Equilíbrio dia/noite (penaliza quem tem muitos turnos de um tipo)

### Acumulações permitidas (configuráveis)

- 2.ª linha + Ambulância 01
- 2.ª linha + Outros Serviços

---

## 🔧 Regras Configuráveis (sem tocar no código)

Na página **Configurações**, é possível alterar:

- Número de elementos por linha
- Hierarquia mínima para chefe de linha
- Peso do equilíbrio dia/noite
- Peso da penalização por repetição de funções
- Peso da manutenção de grupos
- Permissões de acumulação
- Critério de Bombeiro do Dia

---

## 📊 Funcionalidades

- ✅ Gestão completa de bombeiros (perfil, qualificações, funções, indisponibilidades)
- ✅ Hierarquias editáveis sem alterar código
- ✅ Geração automática de escalas com equilíbrio e validação
- ✅ Edição manual com deteção de incompatibilidades em tempo real
- ✅ Validação detalhada de regras operacionais
- ✅ Histórico de escalas e auditoria de alterações
- ✅ Estatísticas por bombeiro (serviços, turnos, funções, saturação)
- ✅ Dashboard com disponibilidade e distribuição por piquetes
- ✅ Configurações ajustáveis via interface

---

## 🛠️ Desenvolvido com

- **Python 3.9+**
- **Streamlit** — Interface web
- **SQLite** — Base de dados local (sem servidor)
