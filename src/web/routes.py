import hmac
import os
import secrets

from flask import (
    Blueprint,
    abort,
    current_app,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
import requests

import src.core.client as client
from src.core.metrics import MetricsCollector
from src.services.dashboard_presenter import preparar_dashboard
import src.services.sigaa_service as sigaa_service

web_bp = Blueprint("web", __name__)


def _store():
    return current_app.extensions["session_store"]


def obter_csrf_token():
    """Retorna o token CSRF da sessão atual ou cria um novo."""
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(24)
        session["csrf_token"] = token
    return token


def _validar_csrf():
    enviado = request.form.get("csrf_token", "")
    esperado = session.get("csrf_token", "")
    if not enviado or not esperado or not hmac.compare_digest(str(enviado), str(esperado)):
        abort(400)


def _obter_sessao_usuario():
    sid = session.get("sid")
    if not sid:
        return None
    entry = _store().get(sid)
    if entry is None:
        session.pop("sid", None)
    return entry


def _encerrar_sessao_atual():
    sid = session.pop("sid", None)
    if sid:
        _store().delete(sid)


def _carregar_dados_sigaa(user_session):
    if user_session.dados_sigaa is not None:
        return "ready", user_session.dados_sigaa

    login_html = user_session.login_html
    login_url = user_session.login_url
    user_session.login_html = None
    user_session.login_url = None

    try:
        dados = sigaa_service.datas_sigaa(
            {"user.login": user_session.usuario, "user.senha": user_session.senha},
            session=user_session.http_session,
            login_html=login_html,
            login_url=login_url,
            metrics=user_session.metrics,
        )
        user_session.dados_sigaa = dados
        return "ready", dados
    except client.SessaoExpiradaError:
        _encerrar_sessao_atual()
        return "expired", None
    except requests.Timeout:
        return "timeout", None
    except requests.ConnectionError:
        return "offline", None
    except requests.HTTPError:
        return "http_error", None
    except requests.RequestException:
        return "request_error", None
    except Exception:
        return "parse_error", None


@web_bp.route("/")
def index():
    if _obter_sessao_usuario() is not None:
        return redirect(url_for("web.dashboard"))
    return redirect(url_for("web.login"))


@web_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if _obter_sessao_usuario() is not None:
            return redirect(url_for("web.dashboard"))
        return render_template("login.html", error_message=None, usuario="")

    _validar_csrf()
    usuario = request.form.get("usuario", "")
    if usuario and not (usuario.isascii() and usuario.isdigit()):
        return render_template(
            "login.html", error_message="Use apenas números no campo Usuário.", usuario=""
        ), 400
    senha = request.form.get("senha", "")

    if not usuario or not senha:
        return render_template(
            "login.html",
            error_message="Não foi possível validar o login. Confira usuário e senha.",
            usuario=usuario,
        )

    dados_login = {"user.login": usuario, "user.senha": senha}
    metrics = MetricsCollector()

    try:
        resultado = client.autenticar(dados_login, metrics=metrics, fase="login")
        if resultado.ok and resultado.session is not None:
            _encerrar_sessao_atual()
            sid = _store().create(
                usuario=usuario,
                senha=senha,
                http_session=resultado.session,
                login_html=resultado.html,
                login_url=resultado.url,
                metrics=metrics,
            )
            session["sid"] = sid
            return redirect(url_for("web.dashboard"), code=303)

        error_message = "Não foi possível validar o login. Confira usuário e senha."
    except requests.Timeout:
        error_message = "O SIGAA demorou para responder. Tente novamente."
    except requests.ConnectionError:
        error_message = "Não foi possível conectar ao SIGAA. Verifique sua internet e tente novamente."
    except requests.RequestException:
        error_message = "O SIGAA retornou uma resposta inesperada. Tente novamente mais tarde."

    return render_template("login.html", error_message=error_message, usuario=usuario)


@web_bp.route("/dashboard")
def dashboard():
    user_session = _obter_sessao_usuario()
    if user_session is None:
        return redirect(url_for("web.login"))

    status, dados = _carregar_dados_sigaa(user_session)
    if status != "ready":
        return render_template("dashboard.html", panel_state=status, vm=None)

    vm = preparar_dashboard(dados)
    if vm["total_disciplinas"] == 0:
        return render_template("dashboard.html", panel_state="empty", vm=vm)

    return render_template("dashboard.html", panel_state="ready", vm=vm)


@web_bp.route("/dashboard/atualizar", methods=["POST"])
def atualizar_dashboard():
    _validar_csrf()
    user_session = _obter_sessao_usuario()
    if user_session is None:
        return redirect(url_for("web.login"))

    user_session.dados_sigaa = None
    return redirect(url_for("web.dashboard"), code=303)


@web_bp.route("/logout", methods=["GET", "POST"])
def logout():
    if request.method == "GET":
        if _obter_sessao_usuario() is None:
            return redirect(url_for("web.login"))
        return render_template("logout.html")

    _validar_csrf()
    _encerrar_sessao_atual()
    return redirect(url_for("web.login"), code=303)


@web_bp.route("/assets/<path:filename>")
def asset_file(filename):
    assets_dir = os.path.join(current_app.root_path, "assets")
    return send_from_directory(assets_dir, filename)
