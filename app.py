import math
import os
import sqlite3
from functools import wraps
from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)

# Melhoria 1: Chave de sessão segura (variável de ambiente ou chave aleatória criptográfica)
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(24)

DB_PATH = "banco_de_dados.db"


def conectar():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            usuario TEXT NOT NULL UNIQUE,
            senha_hash TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS produtos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL UNIQUE,
            quantidade INTEGER NOT NULL DEFAULT 0,
            preco REAL NOT NULL DEFAULT 0.0
        )
    """)
    conn.commit()
    return conn


def login_obrigatorio(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "usuario_id" not in session:
            flash("Faça login para acessar o controle de estoque.", "erro")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


# --- ROTAS DE AUTENTICAÇÃO ---

@app.route("/login", methods=["GET", "POST"])
def login():
    if "usuario_id" in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip().lower()
        senha = request.form.get("senha", "")

        conn = conectar()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM usuarios WHERE usuario = ?", (usuario,))
        conta = cursor.fetchone()
        conn.close()

        if conta and check_password_hash(conta["senha_hash"], senha):
            session["usuario_id"] = conta["id"]
            session["usuario_nome"] = conta["nome"]
            flash(f"Bem-vindo(a), {conta['nome']}!", "ok")
            return redirect(url_for("index"))
        else:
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

        if len(usuario) < 3:
            flash("O nome de usuário deve ter pelo menos 3 caracteres.", "erro")
            return redirect(url_for("registro"))

        if len(senha) < 4:
            flash("A senha deve ter pelo menos 4 caracteres.", "erro")
            return redirect(url_for("registro"))

        if senha != confirmar:
            flash("As senhas não coincidem.", "erro")
            return redirect(url_for("registro"))

        try:
            conn = conectar()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO usuarios (nome, usuario, senha_hash) VALUES (?, ?, ?)",
                (nome, usuario, generate_password_hash(senha)),
            )
            conn.commit()
            conn.close()
            flash("Conta criada com sucesso! Agora faça seu login.", "ok")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash(f"O nome de usuário '{usuario}' já está em uso.", "erro")

    return render_template("registro.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Você saiu da sua conta.", "ok")
    return redirect(url_for("login"))


# --- ROTAS DO ESTOQUE ---

@app.route("/")
@login_obrigatorio
def index():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nome, quantidade, preco FROM produtos ORDER BY id")
    produtos = cursor.fetchall()
    conn.close()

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
    nome = request.form.get("nome", "").strip()
    qtd_raw = request.form.get("quantidade", "").strip()
    preco_raw = request.form.get("preco", "").strip().replace(",", ".")

    # Melhoria 4: Validações rigorosas de nome, quantidade e preço
    if len(nome) < 2:
        flash("O nome do produto deve ter pelo menos 2 caracteres.", "erro")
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

    if quantidade < 0 or quantidade > 1_000_000:
        flash("A quantidade inicial deve estar entre 0 e 1.000.000 unidades.", "erro")
        return redirect(url_for("index"))

    preco = round(preco, 2)

    try:
        conn = conectar()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO produtos (nome, quantidade, preco) VALUES (?, ?, ?)",
            (nome, quantidade, preco),
        )
        conn.commit()
        conn.close()
        flash(f"Produto '{nome}' cadastrado com sucesso!", "ok")
    except sqlite3.IntegrityError:
        flash(f"O produto '{nome}' já existe no estoque.", "erro")

    return redirect(url_for("index"))


@app.route("/movimentar/<int:produto_id>", methods=["POST"])
@login_obrigatorio
def movimentar(produto_id):
    acao = request.form.get("acao")
    if acao not in ("entrada", "saida"):
        flash("Operação de movimentação inválida.", "erro")
        return redirect(url_for("index"))

    try:
        qtd = int(request.form.get("qtd", "").strip())
    except ValueError:
        flash("Digite apenas números inteiros para movimentar o estoque.", "erro")
        return redirect(url_for("index"))

    if qtd <= 0 or qtd > 1_000_000:
        flash("A quantidade movimentada deve ser entre 1 e 1.000.000.", "erro")
        return redirect(url_for("index"))

    delta = qtd if acao == "entrada" else -qtd

    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT nome, quantidade FROM produtos WHERE id = ?", (produto_id,))
    produto = cursor.fetchone()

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
            cursor.execute(
                "UPDATE produtos SET quantidade = ? WHERE id = ?",
                (nova_qtd, produto_id),
            )
            conn.commit()
            flash(f"'{produto['nome']}' atualizado para {nova_qtd} unidades.", "ok")
    conn.close()

    return redirect(url_for("index"))


@app.route("/excluir/<int:produto_id>", methods=["POST"])
@login_obrigatorio
def excluir(produto_id):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
    conn.commit()
    conn.close()
    flash("Produto excluído do estoque.", "ok")
    return redirect(url_for("index"))


if __name__ == "__main__":
    # Melhoria 2: Desativa debug por padrão (seguro para produção)
    modo_debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(debug=modo_debug)