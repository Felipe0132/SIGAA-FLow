import re
import time

from src.core.client import SessaoExpiradaError, _request, eh_sessao_expirada
from src.core.html_parser import get_parser_name, parse_html

try:
    from lxml import html as lxml_html
except ImportError:
    lxml_html = None

_HEADERS_AVA = {
    "Referer": "https://sig.cefetmg.br/sigaa/portais/discente/discente.jsf",
    "Origin": "https://sig.cefetmg.br",
    "Content-Type": "application/x-www-form-urlencoded",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
}


def _somar_notas_textos(textos_colunas):
    """Soma as notas presentes entre a coluna 2 e as últimas 5 colunas."""
    notas_atual = 0.0
    if len(textos_colunas) >= 5:
        for i in range(2, len(textos_colunas) - 5):
            nota = textos_colunas[i].strip().replace(",", ".")
            if nota:
                try:
                    notas_atual += float(nota)
                except ValueError:
                    pass
    return notas_atual


def _extrair_notas_xpath(html_text, nome, metrics=None):
    """Extrai ViewState do formMenu e nota do aluno usando lxml.html + XPath."""
    inicio = time.perf_counter()
    doc = lxml_html.fromstring(html_text)

    forms_menu = doc.xpath('//form[@id="formMenu"]')
    tem_form_menu = bool(forms_menu)
    view_state_freq = None
    if tem_form_menu:
        vs_vals = forms_menu[0].xpath('.//input[@name="javax.faces.ViewState"]/@value')
        if vs_vals:
            view_state_freq = vs_vals[0]

    notas_atual = None
    tabelas = doc.xpath('//table[contains(concat(" ", normalize-space(@class), " "), " tabelaRelatorio ")]')
    if tabelas:
        nome_limpo = " ".join(nome.split()).lower()
        for td in tabelas[0].xpath(".//td"):
            if nome_limpo in " ".join(td.text_content().split()).lower():
                trs = td.xpath("./ancestor::tr[1]")
                if trs:
                    colunas = trs[0].xpath(".//td")
                    notas_atual = _somar_notas_textos([c.text_content() for c in colunas])
                break

    duracao = time.perf_counter() - inicio
    if metrics is not None:
        metrics.registrar_html(fase="dashboard", etapa="notas", duracao_s=duracao)
    return tem_form_menu, view_state_freq, notas_atual


def _extrair_notas_bs(html_text, nome, parser=None, metrics=None):
    """Extrai ViewState do formMenu e nota do aluno usando BeautifulSoup."""
    soup_notas = parse_html(
        html_text,
        parser=parser,
        metrics=metrics,
        fase="dashboard",
        etapa="notas",
    )
    form_menu_notas = soup_notas.find("form", id="formMenu")
    tem_form_menu = bool(form_menu_notas)
    view_state_freq = None
    if form_menu_notas:
        input_vs = form_menu_notas.find("input", {"name": "javax.faces.ViewState"})
        if input_vs and input_vs.get("value") is not None:
            view_state_freq = input_vs["value"]

    relatorio_notas = soup_notas.find("table", {"class": "tabelaRelatorio"})
    notas_atual = None

    if relatorio_notas:
        nome_limpo = " ".join(nome.split()).lower()
        td_nota = None
        for td in relatorio_notas.find_all("td"):
            if nome_limpo in " ".join(td.get_text().split()).lower():
                td_nota = td
                break

        if td_nota:
            linha_nota = td_nota.find_parent("tr")
            if linha_nota:
                colunas = linha_nota.find_all("td")
                notas_atual = _somar_notas_textos([c.text for c in colunas])

    return tem_form_menu, view_state_freq, notas_atual


def get_notas(options_params, session, nome, parser=None, metrics=None):
    """Consulta e extrai a nota acumulada da disciplina para o estudante."""
    options = options_params.get("option", [])
    notas = options[2] if len(options) > 2 else None
    if notas is None:
        return None

    onclick_code = notas.get("onclick", "")
    match_botao = re.search(r"'(formMenu:j_id_[^']+)'", onclick_code)
    if not match_botao:
        return None
    id_botao_notas = match_botao.group(1)

    payload_notas = dict(options_params.get("form_inputs", {}))
    payload_notas["formMenu"] = "formMenu"
    payload_notas[id_botao_notas] = id_botao_notas
    payload_notas["javax.faces.ViewState"] = options_params["view_state"]

    post_url = "https://sig.cefetmg.br/sigaa/ava/index.jsf"
    res_notas = _request(
        session,
        "post",
        post_url,
        data=payload_notas,
        headers=_HEADERS_AVA,
        metrics=metrics,
        fase="dashboard",
        etapa="notas",
    )
    if eh_sessao_expirada(res_notas.text, res_notas.url):
        raise SessaoExpiradaError("Sessão expirada ao consultar notas.")

    if lxml_html is not None and get_parser_name(parser) == "lxml":
        tem_form_menu, view_state_freq, notas_atual = _extrair_notas_xpath(
            res_notas.text,
            nome,
            metrics=metrics,
        )
    else:
        tem_form_menu, view_state_freq, notas_atual = _extrair_notas_bs(
            res_notas.text,
            nome,
            parser=parser,
            metrics=metrics,
        )

    if tem_form_menu:
        try:
            if view_state_freq is not None:
                options_params["view_state"] = view_state_freq
            options_params["url_atual"] = res_notas.url
        except Exception:
            pass

    return notas_atual
