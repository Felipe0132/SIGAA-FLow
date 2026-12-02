from dataclasses import dataclass
import re
import time
import requests

from src.core.html_parser import parse_html

URL_LOGIN = "https://sig.cefetmg.br/sigaa/verTelaLogin.do"
_RE_SESSAO_EXPIRADA = re.compile(
    r"sess[aã]o\s+expir|sua\s+sess[aã]o\s+expirou|efetue\s+o\s+login",
    re.IGNORECASE,
)


class SessaoExpiradaError(Exception):
    """Indica que a sessão autenticada no SIGAA expirou ou voltou para a tela de login."""


@dataclass
class AuthResult:
    """Resultado da autenticação no SIGAA."""

    ok: bool
    session: requests.Session | None = None
    html: str | None = None
    url: str | None = None
    soup: object | None = None


def criar_sessao():
    """Cria uma sessão HTTP isolada para comunicação com o SIGAA."""
    session = requests.Session()
    session.verify = False  # Confia ao enviar dados para ignorar erros de certificado de privacidade (SSL)
    requests.packages.urllib3.disable_warnings()
    return session


def _request(session, method, url, metrics=None, fase=None, etapa=None, **kwargs):
    """Executa uma requisição HTTP, registra o tempo de espera e valida o status."""
    inicio = time.perf_counter()
    try:
        resposta = session.request(method, url, **kwargs)
    finally:
        if metrics is not None:
            metrics.registrar_http(fase=fase, etapa=etapa, duracao_s=time.perf_counter() - inicio)
    resposta.raise_for_status()
    return resposta


def eh_sessao_expirada(html_ou_soup, url=None):
    """Verifica se a resposta corresponde à tela de login ou aviso de sessão expirada."""
    if url and "verTelaLogin.do" in str(url):
        return True
    if html_ou_soup is None:
        return False
    if not isinstance(html_ou_soup, (str, bytes)) and hasattr(html_ou_soup, "find"):
        if html_ou_soup.find("form", {"name": "loginForm"}):
            return True
        texto = html_ou_soup.get_text(" ", strip=True)
        return bool(_RE_SESSAO_EXPIRADA.search(texto))
    texto_html = html_ou_soup.decode("utf-8", errors="ignore") if isinstance(html_ou_soup, bytes) else str(html_ou_soup)
    if re.search(r"<form[^>]*name=[\"']loginForm[\"']", texto_html, re.IGNORECASE):
        return True
    return bool(_RE_SESSAO_EXPIRADA.search(texto_html))


def autenticar(
    dados_login,
    session=None,
    url_login=URL_LOGIN,
    metrics=None,
    fase="login",
    parser=None,
):
    """Autentica no SIGAA reutilizando a sessão informada ou criando uma nova."""
    sessao_interna = session is None
    sessao = criar_sessao() if sessao_interna else session

    try:
        resposta = _request(
            sessao,
            "get",
            url_login,
            metrics=metrics,
            fase=fase,
            etapa="login_page",
        )
        soup = parse_html(
            resposta.text,
            parser=parser,
            metrics=metrics,
            fase=fase,
            etapa="login_page",
        )

        form_login = soup.find("form", {"name": "loginForm"})
        if not form_login or not form_login.get("action"):
            if sessao_interna:
                sessao.close()
            return AuthResult(ok=False)

        action_url = form_login["action"]
        url_login_completa = (
            action_url if action_url.startswith("http") else f"https://sig.cefetmg.br{action_url}"
        )

        resposta_post = _request(
            sessao,
            "post",
            url_login_completa,
            data=dados_login,
            metrics=metrics,
            fase=fase,
            etapa="login_submit",
        )
        soup_post = parse_html(
            resposta_post.text,
            parser=parser,
            metrics=metrics,
            fase=fase,
            etapa="login_submit",
        )

        credenciais_invalidas = soup_post.find(
            "center", string=re.compile(r"Usuário e/ou senha inválidos")
        )
        if credenciais_invalidas or soup_post.find("form", {"name": "loginForm"}):
            if sessao_interna:
                sessao.close()
            return AuthResult(ok=False)

        return AuthResult(
            ok=True,
            session=sessao,
            html=resposta_post.text,
            url=resposta_post.url,
            soup=soup_post,
        )
    except Exception:
        if sessao_interna:
            sessao.close()
        raise


def teste_login(dados_login, metrics=None, parser=None):
    """Valida as credenciais de login sem manter a sessão aberta."""
    resultado = autenticar(dados_login, metrics=metrics, fase="login", parser=parser)
    if resultado.session is not None:
        resultado.session.close()
    return resultado.soup if resultado.ok else False


def logar(url_login, dados_login, session, metrics=None, fase="dashboard", parser=None):
    """Realiza o login em uma sessão HTTP já existente."""
    resultado = autenticar(
        dados_login,
        session=session,
        url_login=url_login,
        metrics=metrics,
        fase=fase,
        parser=parser,
    )
    return resultado.soup if resultado.ok else False
