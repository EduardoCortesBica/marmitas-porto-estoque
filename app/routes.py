from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, current_app
from app.services import produtos as servico
from app.services.validade import classificar
from app.data import produtos as dados

pages = Blueprint("pages", __name__)


@pages.get("/")
def index():
    return render_template("index.html")


@pages.get("/produtos")
def produtos():
    return render_template("produtos.html", produtos=dados.listar(current_app.config["DATABASE"]))


@pages.route("/produtos/novo", methods=["GET", "POST"])
@pages.route("/produtos/<int:id_produto>/editar", methods=["GET", "POST"])
def produto_form(id_produto=None):
    banco = current_app.config["DATABASE"]
    produto = dados.buscar(banco, id_produto) if id_produto else {}
    if id_produto and produto is None:
        abort(404)
    if request.method == "POST":
        produto = request.form.to_dict()
        try:
            valores = servico.validar(produto)
            if id_produto:
                if not dados.salvar(banco, valores, id_produto):
                    abort(404)
            else:
                dados.salvar(banco, valores)
            flash("Produto salvo com sucesso.", "success")
            return redirect(url_for("pages.produtos"))
        except ValueError as erro:
            flash(str(erro), "danger")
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
    produtos = dados.listar(current_app.config["DATABASE"])
    return render_template("validade.html", produtos=classificar(produtos))
