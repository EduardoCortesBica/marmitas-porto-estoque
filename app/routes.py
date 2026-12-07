from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, current_app, session
import sqlite3
from app.services import produtos as servico
from app.services import aproveitamentos as servico_aproveitamentos
from app.services.validade import classificar, indicadores
from app.data import produtos as dados
from app.data import aproveitamentos as dados_aproveitamentos
from app.data import autenticacao
from app.data.database import verificar_banco

pages = Blueprint("pages", __name__)


@pages.get("/favicon.ico")
def favicon():
    return "", 204


@pages.get("/health")
def health():
    try:
        verificar_banco(current_app.config["DATABASE"])
    except sqlite3.Error:
        return {"status": "indisponível"}, 503
    return {"status": "ok"}, 200


@pages.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        nome = request.form.get("nome_usuario", "").strip()
        senha = request.form.get("senha", "")
        token, bloqueado = autenticacao.autenticar(
            current_app.config["DATABASE"], nome, senha, request.remote_addr or "desconhecida"
        )
        if token:
            if session.get("auth_token"):
                autenticacao.encerrar(current_app.config["DATABASE"], session["auth_token"])
            session.clear()
            session.permanent = True
            session["auth_token"] = token
            return redirect(url_for("pages.index"))
        flash("Muitas tentativas. Aguarde 15 minutos." if bloqueado else "Usuário ou senha inválidos.", "danger")
    return render_template("login.html")


@pages.post("/sair")
def sair():
    autenticacao.encerrar(current_app.config["DATABASE"], session.get("auth_token"))
    session.clear()
    return redirect(url_for("pages.login"))


@pages.get("/")
def index():
    produtos = dados.listar(current_app.config["DATABASE"])
    return render_template("index.html", indicadores=indicadores(produtos))


@pages.get("/produtos")
def produtos():
    return render_template("produtos.html", produtos=dados.listar(current_app.config["DATABASE"]))


@pages.route("/produtos/novo", methods=["GET", "POST"])
@pages.route("/produtos/<int:id_produto>/editar", methods=["GET", "POST"])
def produto_form(id_produto=None):
    banco = current_app.config["DATABASE"]
    with dados.conectar(banco) as conexao:
        produto = dados.buscar_com_historico(conexao, id_produto) if id_produto else {}
    if id_produto and produto is None:
        abort(404)
    if request.method == "POST":
        produto = request.form.to_dict()
        try:
            if id_produto:
                if not dados.editar(banco, id_produto, produto, servico.validar_edicao):
                    abort(404)
            else:
                dados.salvar(banco, servico.validar(produto))
            flash("Produto salvo com sucesso.", "success")
            return redirect(url_for("pages.produtos"))
        except ValueError as erro:
            flash(str(erro), "danger")
            if id_produto:
                with dados.conectar(banco) as conexao:
                    atual = dados.buscar_com_historico(conexao, id_produto)
                if atual is None:
                    abort(404)
                if atual["tem_historico"]:
                    produto.update(nome=atual["nome"], unidade=atual["unidade"], tem_historico=True)
    return render_template("produto_form.html", produto=produto, id_produto=id_produto, unidades=servico.UNIDADES)


@pages.route("/produtos/<int:id_produto>/excluir", methods=["GET", "POST"])
def produto_excluir(id_produto):
    banco = current_app.config["DATABASE"]
    produto = dados.buscar(banco, id_produto)
    if produto is None:
        abort(404)
    if request.method == "POST":
        resultado = dados.excluir(banco, id_produto)
        if resultado == "historico":
            flash("O produto possui histórico de aproveitamento e não pode ser excluído.", "danger")
        elif resultado == "excluido":
            flash("Produto excluído com sucesso.", "success")
        else:
            abort(404)
        return redirect(url_for("pages.produtos"))
    return render_template("produto_excluir.html", produto=produto)


@pages.get("/validade")
def validade():
    banco = current_app.config["DATABASE"]
    produtos = dados.listar(banco)
    return render_template("validade.html", produtos=classificar(produtos),
                           historico=dados_aproveitamentos.listar(banco))


@pages.post("/produtos/<int:id_produto>/aproveitar")
def registrar_aproveitamento(id_produto):
    try:
        servico_aproveitamentos.registrar(current_app.config["DATABASE"], id_produto, request.form)
        flash("Aproveitamento registrado e estoque atualizado.", "success")
    except ValueError as erro:
        flash(str(erro), "danger")
    except sqlite3.Error:
        current_app.logger.exception("Erro ao registrar aproveitamento")
        flash("Não foi possível registrar o aproveitamento. Tente novamente.", "danger")
    return redirect(url_for("pages.validade"))
