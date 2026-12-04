comentario do yann,
1. Bug Crítico (Quebra o sistema): Nome errado da tabela no banco
Onde está: Linha 20, dentro da função conectar().

O erro: O código cria a tabela chamada m (CREATE TABLE IF NOT EXISTS m), enquanto todas as rotas (/login e /registro) tentam ler e gravar na tabela usuarios.

Impacto: Gera erro 500 (Internal Server Error) imediatamente ao tentar cadastrar ou entrar.

2. Vazamento de Conexão no Banco (conn.close() ignorado em caso de erro)
Onde está: Na rota /registro (dentro do bloco try...except sqlite3.IntegrityError, por volta da linha 105) e na rota /cadastrar (por volta da linha 170).

O erro: O comando conn.close() está dentro do bloco try, logo após conn.commit(). Se alguém tentar cadastrar um usuário ou produto que já existe, o Python dispara sqlite3.IntegrityError, pula direto para o except e nunca fecha a conexão (conn), deixando o arquivo banco_de_dados.db travado (database is locked) se houver múltiplos acessos simultâneos.

Como corrigir: Usar with conectar() as conn: ou colocar conn.close() dentro de um bloco finally:.

3. Falha de Case-Sensitivity em Produtos Duplicados
Onde está: Na rota /cadastrar (linha 145) e na definição da tabela produtos (nome TEXT NOT NULL UNIQUE).

O erro: No cadastro de usuário (/registro), o código converte o texto para minúsculo com .lower(), mas no cadastro de produtos (/cadastrar), usa apenas request.form.get("nome", "").strip().

Impacto: O sistema permite cadastrar "Teclado", "teclado" e "TECLADO" como três produtos diferentes no estoque, burlando a regra de produto único (UNIQUE).

4. Revalidação Desnecessária do Schema a Cada Requisição
Onde está: Função conectar().

O erro: Toda vez que qualquer página é aberta, adicionada ou excluída, conectar() executa dois comandos CREATE TABLE IF NOT EXISTS e um conn.commit().

Impacto: Sobrecarga desnecessária de escrita no disco em cada clique do usuário — a criação das tabelas (inicializar_banco()) deve rodar apenas uma vez quando o servidor inicia.

5. Perda de Sessões ao Reiniciar o Servidor
Onde está: Linha 11 (app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(24)).

O erro: Como a variável SECRET_KEY não está configurada no ambiente, toda vez que o servidor é reiniciado, os.urandom(24) gera uma chave aleatória nova, invalidando os cookies de login e deslogando todos os usuários conectados.

6. Falta de Tratamento para Banco Inacessível (sqlite3.OperationalError)
Onde está: Em todas as rotas que acessam o banco (/login, /registro, /, /cadastrar, /movimentar, /excluir).

O erro: Os blocos try/except capturam apenas sqlite3.IntegrityError ou ValueError. Se o banco estiver bloqueado ou corrompido, a aplicação quebra com tela de erro 500 em vez de exibir uma mensagem amigável via flash().

nota pessoal: arrumei o codigo do guilherme e aqui o codigo corrigido
import math
import os
import sqlite3
from functools import wraps
from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

# ==========================================
# CONSTANTES E CONFIGURAÇÃO DA APLICAÇÃO
# ==========================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "banco_de_dados.db")
MIN_TAMANHO_USUARIO = 3
MIN_TAMANHO_SENHA = 4
MIN_TAMANHO_PRODUTO = 2
MAX_QUANTIDADE_ESTOQUE = 1_000_000

app = Flask(__name__)

# Correção 5: Chave de sessão persistente para evitar logout ao reiniciar o servidor
app.secret_key = os.environ.get("SECRET_KEY", "chave-secreta-estoque-sa-2026")


# ==========================================
# CAMADA DE BANCO DE DADOS (SQLITE REFATORADO)
# ==========================================
def conectar() -> sqlite3.Connection:
    """Retorna uma conexão com o banco SQLite configurada para acesso por nome de coluna."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def inicializar_banco() -> None:
    """Cria as tabelas uma única vez na inicialização do servidor (Correções 1 e 4)."""
    with conectar() as conn:
        # Correção 1: Nome da tabela corrigido de 'm' para 'usuarios'
        conn.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                usuario TEXT NOT NULL UNIQUE,
                senha_hash TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS produtos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL UNIQUE,
                quantidade INTEGER NOT NULL DEFAULT 0,
                preco REAL NOT NULL DEFAULT 0.0
            )
        """)


def login_obrigatorio(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "usuario_id" not in session:
            flash("Faça login para acessar o controle de estoque.", "erro")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


# Inicializa as tabelas apenas ao subir a aplicação
inicializar_banco()


# ==========================================
# ROTAS DE AUTENTICAÇÃO
# ==========================================
@app.route("/login", methods=["GET", "POST"])
def login():
    if "usuario_id" in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip().lower()
        senha = request.form.get("senha", "")

        try:
            # Correção 2: Context manager 'with' garante fechamento da conexão
            with conectar() as conn:
                conta = conn.execute(
                    "SELECT * FROM usuarios WHERE usuario = ?",
                    (usuario,),
                ).fetchone()
        except sqlite3.OperationalError:
            flash("Erro ao acessar o banco de dados. Tente novamente.", "erro")
            return render_template("login.html")

        if conta and check_password_hash(conta["senha_hash"], senha):
            session["usuario_id"] = conta["id"]
            session["usuario_nome"] = conta["nome"]
            flash(f"Bem-vindo(a), {conta['nome']}!", "ok")
            return redirect(url_for("index"))

        flash("Usuário ou senha incorretos.", "erro")

    return render_template("login.html")


@app.route("/registro", methods=["GET", "POST"])
def registro():
    if "usuario_id" in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        usuario = request.form.get("usuario", "").strip().lower()
        senha = request.form.get("senha", "")
        confirmar = request.form.get("confirmar_senha", "")

        if not nome or not usuario or not senha:
            flash("Preencha todos os campos.", "erro")
            return redirect(url_for("registro"))

        if len(usuario) < MIN_TAMANHO_USUARIO:
            flash(f"O nome de usuário deve ter pelo menos {MIN_TAMANHO_USUARIO} caracteres.", "erro")
            return redirect(url_for("registro"))

        if len(senha) < MIN_TAMANHO_SENHA:
            flash(f"A senha deve ter pelo menos {MIN_TAMANHO_SENHA} caracteres.", "erro")
            return redirect(url_for("registro"))

        if senha != confirmar:
            flash("As senhas não coincidem.", "erro")
            return redirect(url_for("registro"))

        try:
            # Correção 2 e 6: Fecha conexão automaticamente e trata erros operacionais
            with conectar() as conn:
                conn.execute(
                    "INSERT INTO usuarios (nome, usuario, senha_hash) VALUES (?, ?, ?)",
                    (nome, usuario, generate_password_hash(senha)),
                )
            flash("Conta criada com sucesso! Agora faça seu login.", "ok")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash(f"O nome de usuário '{usuario}' já está em uso.", "erro")
        except sqlite3.OperationalError:
            flash("Erro ao salvar conta no banco de dados.", "erro")

    return render_template("registro.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Você saiu da sua conta.", "ok")
    return redirect(url_for("login"))


# ==========================================
# ROTAS DO ESTOQUE
# ==========================================
@app.route("/")
@login_obrigatorio
def index():
    try:
        with conectar() as conn:
            produtos = conn.execute(
                "SELECT id, nome, quantidade, preco FROM produtos ORDER BY id"
            ).fetchall()
    except sqlite3.OperationalError:
        produtos = []
        flash("Não foi possível carregar os produtos do banco de dados.", "erro")

    soma_geral = sum(p["quantidade"] * p["preco"] for p in produtos)
    total_itens = sum(p["quantidade"] for p in produtos)

    return render_template(
        "index.html",
        produtos=produtos,
        soma_geral=soma_geral,
        total_itens=total_itens,
        usuario_nome=session.get("usuario_nome"),
    )


@app.route("/cadastrar", methods=["POST"])
@login_obrigatorio
def cadastrar():
    # Correção 3: Padroniza capitalização (capitalize) para evitar duplicatas como 'Teclado' e 'teclado'
    nome = " ".join(request.form.get("nome", "").strip().split()).capitalize()
    qtd_raw = request.form.get("quantidade", "").strip()
    preco_raw = request.form.get("preco", "").strip().replace(",", ".")

    if len(nome) < MIN_TAMANHO_PRODUTO:
        flash(f"O nome do produto deve ter pelo menos {MIN_TAMANHO_PRODUTO} caracteres.", "erro")
        return redirect(url_for("index"))

    try:
        quantidade = int(qtd_raw)
        preco = float(preco_raw)
    except ValueError:
        flash("Informe valores numéricos válidos para quantidade (inteiro) e preço.", "erro")
        return redirect(url_for("index"))

    if not math.isfinite(preco) or preco <= 0:
        flash("O preço unitário deve ser maior que R$ 0,00.", "erro")
        return redirect(url_for("index"))

    if quantidade < 0 or quantidade > MAX_QUANTIDADE_ESTOQUE:
        flash(f"A quantidade inicial deve estar entre 0 e {MAX_QUANTIDADE_ESTOQUE:,} unidades.", "erro")
        return redirect(url_for("index"))

    preco = round(preco, 2)

    try:
        with conectar() as conn:
            conn.execute(
                "INSERT INTO produtos (nome, quantidade, preco) VALUES (?, ?, ?)",
                (nome, quantidade, preco),
            )
        flash(f"Produto '{nome}' cadastrado com sucesso!", "ok")
    except sqlite3.IntegrityError:
        flash(f"O produto '{nome}' já existe no estoque.", "erro")
    except sqlite3.OperationalError:
        flash("Erro ao cadastrar produto no banco de dados.", "erro")

    return redirect(url_for("index"))


@app.route("/movimentar/<int:produto_id>", methods=["POST"])
@login_obrigatorio
def movimentar(produto_id: int):
    acao = request.form.get("acao")
    if acao not in ("entrada", "saida"):
        flash("Operação de movimentação inválida.", "erro")
        return redirect(url_for("index"))

    try:
        qtd = int(request.form.get("qtd", "").strip())
    except ValueError:
        flash("Digite apenas números inteiros para movimentar o estoque.", "erro")
        return redirect(url_for("index"))

    if qtd <= 0 or qtd > MAX_QUANTIDADE_ESTOQUE:
        flash(f"A quantidade movimentada deve ser entre 1 e {MAX_QUANTIDADE_ESTOQUE:,}.", "erro")
        return redirect(url_for("index"))

    delta = qtd if acao == "entrada" else -qtd

    try:
        with conectar() as conn:
            produto = conn.execute(
                "SELECT nome, quantidade FROM produtos WHERE id = ?",
                (produto_id,),
            ).fetchone()

            if not produto:
                flash("Produto não encontrado.", "erro")
            else:
                nova_qtd = produto["quantidade"] + delta
                if nova_qtd < 0:
                    flash(
                        f"Estoque insuficiente para '{produto['nome']}'. Disponível: {produto['quantidade']}.",
                        "erro",
                    )
                else:
                    conn.execute(
                        "UPDATE produtos SET quantidade = ? WHERE id = ?",
                        (nova_qtd, produto_id),
                    )
                    flash(f"'{produto['nome']}' atualizado para {nova_qtd} unidades.", "ok")
    except sqlite3.OperationalError:
        flash("Erro ao atualizar estoque no banco de dados.", "erro")

    return redirect(url_for("index"))


@app.route("/excluir/<int:produto_id>", methods=["POST"])
@login_obrigatorio
def excluir(produto_id: int):
    try:
        with conectar() as conn:
            conn.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
        flash("Produto excluído do estoque.", "ok")
    except sqlite3.OperationalError:
        flash("Erro ao excluir produto do banco de dados.", "erro")

    return redirect(url_for("index"))


if __name__ == "__main__":
    modo_debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(debug=modo_debug)