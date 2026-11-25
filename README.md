# Sistema de Controle de Estoque — SA Guilherme

Aplicação web desenvolvida em **Python (Flask)** com banco de dados **SQLite**, interface em **HTML5/CSS3** e sistema de autenticação de usuários.

## Funcionalidades

- **Autenticação e Segurança:**
  - Cadastro de novos usuários com validação de campos.
  - Login com verificação de senha criptografada (`Werkzeug Security` / hash).
  - Proteção de rotas via sessão (`SECRET_KEY` configurável por variável de ambiente).
- **Gerenciamento de Estoque:**
  - Cadastro de produtos com nome único, quantidade inicial e preço unitário.
  - Validação de valores negativos, nulos ou inválidos.
  - Controle de **Entrada (+)** e **Saída (-)** com bloqueio automático caso a saída seja maior que o saldo disponível.
  - Exclusão de produtos com confirmação.
  - Cálculo automático do valor total por item e do valor geral somado em estoque.
- **Usabilidade:**
  - Filtro instantâneo por nome ou ID do produto.
  - Atalhos de teclado: `[1]` foca no cadastro de novo produto e `[W / S]` navega pelos itens da tabela.

## Estrutura do Projeto

- `app.py` — Aplicação Flask, rotas, validações e conexão com SQLite.
- `requirements.txt` — Dependências do projeto.
- `static/style.css` — Estilização da interface.
- `templates/index.html` — Painel principal do estoque.
- `templates/login.html` — Tela de login.
- `templates/registro.html` — Tela de cadastro de conta.

## Como Executar Localmente

1. Clone o repositório e entre na pasta:
   `git clone https://github.com/guiguiba0407-dotcom/sa-guilherme.git`
   `cd sa-guilherme`

2. Instale as dependências:
   `pip install -r requirements.txt`

3. Inicie a aplicação:
   `python app.py`

4. Abra no navegador o endereço: `http://127.0.0.1:5000`