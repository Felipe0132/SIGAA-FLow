import src.core.client as client
import src.parsers.turmas_parser as turmas_parser
import src.parsers.saldo_ru_parser as saldo_parser
import src.services.materia_service as materia_service

URL_LOGIN = client.URL_LOGIN
URL_DISCENTE = "https://sig.cefetmg.br/sigaa/portais/discente/discente.jsf"
URL_SALDO = "https://sig.cefetmg.br/sigaa/entrarSistema.do?sistema=sipac&vinculoDiscente=true&url=restaurante/vendas/saldo_cartao.jsf?voltar=/sigaa/verPortalDiscente" # URL saldo fica em outro sistema, com o L[ nao A[ como outros do proprio SIGAA


def _coletar_com_sessao(session, login_html=None, login_url=None, metrics=None, parser=None):
    """Coleta turmas, notas, frequência, tarefas e saldo do RU em uma sessão autenticada."""
    nome = None
    if login_html is not None:
        nome = turmas_parser.get_nome(
            login_html,
            parser=parser,
            metrics=metrics,
            fase="dashboard",
            etapa="nome_login",
        )

    # Preservamos o GET de URL_DISCENTE porque, sem acesso autorizado ao SIGAA real,
    # não é possível comprovar que o POST do login sempre retorna o portal completo
    # com todas as turmas e formulários válidos.
    tabela_materias, nome_portal = turmas_parser.carregar_portal_discente(
        URL_DISCENTE,
        session,
        parser=parser,
        metrics=metrics,
    )
    if not nome:
        nome = nome_portal

    if not tabela_materias:
        print("Falha ao carregar turmas")
        return {}

    data_materias = {}
    for materia in tabela_materias:
        data_materias.update(
            materia_service.get_datas_by_materia(
                materia,
                URL_DISCENTE,
                session,
                nome,
                parser=parser,
                metrics=metrics,
            )
        )

    saldo = saldo_parser.get_saldo(
        URL_SALDO,
        session,
        parser=parser,
        metrics=metrics,
    )

    return {
        "nome": nome,
        "saldo": saldo,
        "data_materias": data_materias,
    }


def datas_sigaa(
    dados_login,
    session=None,
    login_html=None,
    login_url=None,
    metrics=None,
    parser=None,
):
    """Coleta os dados acadêmicos do SIGAA reaproveitando a sessão autenticada quando fornecida."""
    sessao_propria = session is None
    sessao = client.criar_sessao() if sessao_propria else session

    try:
        if sessao_propria:
            auth = client.autenticar(
                dados_login,
                session=sessao,
                url_login=URL_LOGIN,
                metrics=metrics,
                fase="dashboard",
                parser=parser,
            )
            if not auth.ok:
                print("Falha no login")
                return {}
            login_html = auth.html
            login_url = auth.url

        try:
            return _coletar_com_sessao(
                sessao,
                login_html=login_html,
                login_url=login_url,
                metrics=metrics,
                parser=parser,
            )
        except client.SessaoExpiradaError:
            if sessao_propria or not dados_login or not dados_login.get("user.login"):
                raise
            sessao.cookies.clear()
            reauth = client.autenticar(
                dados_login,
                session=sessao,
                url_login=URL_LOGIN,
                metrics=metrics,
                fase="dashboard",
                parser=parser,
            )
            if not reauth.ok:
                raise client.SessaoExpiradaError("Sessão expirada no SIGAA.")
            return _coletar_com_sessao(
                sessao,
                login_html=reauth.html,
                login_url=reauth.url,
                metrics=metrics,
                parser=parser,
            )
    finally:
        if sessao_propria:
            sessao.close()
