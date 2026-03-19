# Sistema de Conciliação Bancária

Aplicação desktop para gerenciamento e consulta de códigos contábeis em escritórios de contabilidade.

---

## Requisitos

- **Python 3.8+** (tkinter já incluso na instalação padrão do Python)
- Nenhuma dependência externa necessária (apenas bibliotecas padrão)

---

## Como Executar

### Windows
```bat
cd conciliacao
python main.py
```

### Linux / macOS
```bash
cd conciliacao
python3 main.py
```

> Na primeira execução, o banco de dados `data/conciliacao.db` será criado automaticamente com dados de exemplo.

---

## Estrutura de Pastas

```
conciliacao/
├── main.py                    # Ponto de entrada + interface gráfica
├── database/
│   ├── __init__.py
│   └── db.py                  # Conexão SQLite e criação do schema
├── logic/
│   ├── __init__.py
│   └── operacoes.py           # CRUD e regras de negócio
├── data/
│   └── conciliacao.db         # Banco gerado automaticamente
└── README.md
```

---

## Funcionalidades

### 🔍 Busca Rápida (Dashboard)
- Campo de busca estilo Google
- Pesquisa em tempo real (a partir de 2 caracteres)
- Busca por: razão social, CNPJ, código de histórico, descrição, código de conciliação

### 📋 Históricos
- CRUD completo de códigos de histórico (ex: 59 = "valor referente")
- Duplo clique na tabela para editar
- Proteção contra duplicidade de código

### 🔢 Códigos de Conciliação
- CRUD completo de códigos financeiros (ex: 492 = "lançamento financeiro padrão")
- Duplo clique na tabela para editar

### 🏢 Empresas
- Cadastro com Razão Social, CNPJ e Grupo
- CNPJ com validação de formato (14 dígitos) e unicidade
- Exclusão lógica (desativação)

### 🔗 Regras de Conciliação
- Vinculação: Empresa + Histórico + Código de Conciliação
- Campo de Tipo: débito / crédito / ambos
- Observação livre

### 📊 Relatórios
- Cards com totais de cada entidade
- Ranking dos termos mais buscados

---

## Regras de Negócio

| Conceito | Exemplo | Descrição |
|---|---|---|
| Histórico | 59 | Descrição padrão do lançamento |
| Código Conciliação | 492 | Código financeiro do sistema |
| Regra | Empresa X usa hist. 59 + cód. 492 em débito | Vínculo entre os três |

- Um histórico pode estar vinculado a vários códigos de conciliação
- Uma empresa pode ter regras específicas
- CNPJ é único por empresa

---

## Expansão Futura (sugestões)

- [ ] Exportar relatórios para Excel/PDF
- [ ] Importar regras via planilha
- [ ] Auditoria completa (quem alterou o quê)
- [ ] Filtros avançados na tabela de busca
- [ ] Tela de configurações
- [ ] Backup automático do banco
- [ ] Integração com sistemas contábeis via API
