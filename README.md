# 💰 Controle de Despesas Melhorado

Sistema web de controle financeiro pessoal desenvolvido com **Python + Flask**. Permite registrar receitas e despesas, visualizar gráficos e gerenciar finanças mensais com facilidade.

---

## ✨ Funcionalidades

- 🔐 **Autenticação** — Cadastro e login de usuários com senha criptografada
- ➕ **Transações** — Adicionar receitas e despesas com categoria e data
- 🔄 **Compras Parceladas** — Divide o valor automaticamente nos meses
- 📅 **Despesas Recorrentes** — Cadastre contas fixas mensais (aluguel, internet, etc.)
- 💵 **Renda Recorrente** — Registre salários e rendas fixas
- 🏷️ **Categorias Personalizadas** — Crie novas categorias ao selecionar "Outros"
- 📊 **Gráfico de Pizza** — Distribuição de despesas por categoria
- 📈 **Gráfico de Barras** — Comparativo mensal de receitas vs despesas
- 🔍 **Filtros** — Filtre por mês, ano e categoria
- ✏️ **Editar / Excluir** — Gerencie transações existentes
- 🌙 **Modo Escuro** — Interface com tema claro e escuro

---

## 🛠️ Tecnologias

| Tecnologia | Uso |
|---|---|
| Python 3.11+ | Linguagem principal |
| Flask 3.0 | Framework web |
| Flask-SQLAlchemy | ORM / banco de dados |
| Flask-Login | Gerenciamento de sessão |
| Flask-Bcrypt | Criptografia de senhas |
| SQLite | Banco de dados local |
| Bootstrap 5 | Interface responsiva |
| Chart.js | Gráficos interativos |

---

## 🚀 Como Executar

### 1. Clone o repositório

```bash
git clone https://github.com/Ulisses1996/controle_despesas_melhorado.git
cd controle_despesas_melhorado
```

### 2. Crie um ambiente virtual (recomendado)

```bash
python -m venv venv

# Linux/macOS
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

### 4. Execute a aplicação

```bash
python run.py
```

### 5. Acesse no navegador

```
http://localhost:5000
```

---

## 📁 Estrutura do Projeto

```
controle_despesas_melhorado/
├── app/
│   ├── __init__.py          # Configuração e inicialização do Flask
│   ├── models.py            # Modelos do banco de dados
│   ├── routes.py            # Rotas e lógica da aplicação
│   ├── static/
│   │   └── style.css        # Estilos e modo escuro
│   └── templates/
│       ├── layout.html      # Template base
│       ├── index.html       # Painel principal
│       ├── login_register.html  # Login e cadastro
│       └── editar_transacao.html # Edição de transação
├── requirements.txt         # Dependências do projeto
├── run.py                   # Ponto de entrada da aplicação
├── CHANGELOG.md             # Histórico de mudanças
└── README.md                # Este arquivo
```

---

## 📖 Como Usar

### Cadastro e Login
1. Acesse a aplicação e clique em **Cadastrar**
2. Crie seu usuário e senha
3. Faça login para acessar o painel

### Adicionando Transações
- **Transação simples**: Preencha descrição, valor, data, tipo (Renda/Despesa) e categoria
- **Compra parcelada**: Informe o valor total e número de parcelas — o sistema distribui automaticamente
- **Despesa recorrente**: Cadastre contas fixas com dia de vencimento
- **Renda recorrente**: Registre salários com dia de recebimento

### Categoria Personalizada
1. Selecione **"Outros"** na lista de categorias
2. Um campo extra aparecerá para você digitar o nome
3. A categoria é criada e fica disponível para uso futuro

### Filtros
Use os filtros no topo da página para visualizar transações por **mês**, **ano** ou **categoria**.

---

## 🔄 Changelog

Consulte o arquivo [CHANGELOG.md](CHANGELOG.md) para ver o histórico completo de mudanças.

---

## 📄 Licença

Este projeto é de uso pessoal e educacional.
