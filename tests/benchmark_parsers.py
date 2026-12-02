import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from bs4 import BeautifulSoup
from lxml import html as lxml_html
import requests

import src.core.client as client
from src.core.metrics import MetricsCollector
import src.services.sigaa_service as sigaa_service
from tests import fixtures


class FakeResponse:
    def __init__(self, text, url, status_code=200):
        self.text = text
        self.url = url
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


class FakeSigaaTransport:
    def __init__(self, http_delay_s=0.0):
        self.http_delay_s = http_delay_s
        self.calls = []
        self.active_turma = None

    def handle(self, method, url, data=None, **kwargs):
        if self.http_delay_s > 0:
            time.sleep(self.http_delay_s)

        self.calls.append((method.upper(), url))

        if "verTelaLogin.do" in url and method.lower() == "get":
            return FakeResponse(fixtures.HTML_LOGIN_PAGE, url)

        if "logar.do" in url and method.lower() == "post":
            if data and data.get("user.login") == "aluno" and data.get("user.senha") == "correta":
                return FakeResponse(
                    fixtures.HTML_PORTAL_DISCENTE,
                    "https://sig.cefetmg.br/sigaa/portais/discente/discente.jsf",
                )
            return FakeResponse(fixtures.HTML_LOGIN_INVALIDO, url)

        if "discente.jsf" in url and method.lower() == "get":
            return FakeResponse(fixtures.HTML_PORTAL_DISCENTE, url)

        if "discente.jsf" in url and method.lower() == "post":
            turma_id = (data or {}).get("frontEndIdTurma")
            self.active_turma = turma_id
            return FakeResponse(
                fixtures.AVA_PAGES_POR_TURMA[turma_id]["menu"],
                "https://sig.cefetmg.br/sigaa/ava/index.jsf",
            )

        if "ava/index.jsf" in url and method.lower() == "post":
            turma = fixtures.AVA_PAGES_POR_TURMA[self.active_turma]
            data_keys = " ".join((data or {}).keys())
            if "_22" in data_keys:
                return FakeResponse(turma["notas"], "https://sig.cefetmg.br/sigaa/ava/index.jsf")
            if "_20" in data_keys:
                return FakeResponse(turma["frequencia"], "https://sig.cefetmg.br/sigaa/ava/index.jsf")
            if "_82" in data_keys:
                return FakeResponse(turma["tarefas"], "https://sig.cefetmg.br/sigaa/ava/index.jsf")

        if "entrarSistema.do" in url and method.lower() == "get":
            return FakeResponse(fixtures.HTML_SALDO_RU_VALIDO, url)

        raise AssertionError(f"Unhandled request: {method} {url}")


def make_session_factory(transport):
    class MockSession:
        def __init__(self):
            self.verify = True
            self.cookies = {}
            self.closed = False

        def request(self, method, url, **kwargs):
            return transport.handle(method, url, **kwargs)

        def get(self, url, **kwargs):
            return self.request("get", url, **kwargs)

        def post(self, url, **kwargs):
            return self.request("post", url, **kwargs)

        def close(self):
            self.closed = True

    return MockSession


def benchmark_html_parsers(iterations=200):
    paginas = {
        "login": fixtures.HTML_LOGIN_PAGE,
        "portal_discente": fixtures.HTML_PORTAL_DISCENTE,
        "ava_menu": fixtures.AVA_PAGES_POR_TURMA["TURMA_HASH_001"]["menu"],
        "notas": fixtures.AVA_PAGES_POR_TURMA["TURMA_HASH_001"]["notas"],
        "frequencia": fixtures.AVA_PAGES_POR_TURMA["TURMA_HASH_001"]["frequencia"],
        "tarefas": fixtures.AVA_PAGES_POR_TURMA["TURMA_HASH_001"]["tarefas"],
        "saldo_ru": fixtures.HTML_SALDO_RU_VALIDO,
    }

    resultados = {}
    for nome, html in paginas.items():
        t0 = time.perf_counter()
        for _ in range(iterations):
            BeautifulSoup(html, "html.parser")
        t_hp = (time.perf_counter() - t0) / iterations

        t0 = time.perf_counter()
        for _ in range(iterations):
            BeautifulSoup(html, "lxml")
        t_lx = (time.perf_counter() - t0) / iterations

        speedup = t_hp / t_lx if t_lx > 0 else 0.0
        resultados[nome] = {
            "html_parser_ms": t_hp * 1000,
            "lxml_ms": t_lx * 1000,
            "speedup_x": speedup,
        }

    # Teste específico de extração com lxml.html + XPath vs BeautifulSoup(lxml) na página de notas
    notas_html = paginas["notas"]
    nome_limpo = " ".join(fixtures.ESTUDANTE_NOME.split()).lower()

    t0 = time.perf_counter()
    for _ in range(iterations):
        soup = BeautifulSoup(notas_html, "lxml")
        relatorio = soup.find("table", {"class": "tabelaRelatorio"})
        nota_bs = None
        if relatorio:
            for td in relatorio.find_all("td"):
                if nome_limpo in " ".join(td.get_text().split()).lower():
                    cols = td.find_parent("tr").find_all("td")
                    nota_bs = sum(
                        float(cols[i].text.strip().replace(",", "."))
                        for i in range(2, len(cols) - 5)
                        if cols[i].text.strip()
                    )
                    break
    t_bs_notas = (time.perf_counter() - t0) / iterations

    t0 = time.perf_counter()
    for _ in range(iterations):
        doc = lxml_html.fromstring(notas_html)
        trs = doc.xpath('//table[contains(@class, "tabelaRelatorio")]//tr')
        nota_xp = None
        for tr in trs:
            tds = tr.xpath("./td")
            if any(nome_limpo in " ".join(td.text_content().split()).lower() for td in tds):
                nota_xp = sum(
                    float(tds[i].text_content().strip().replace(",", "."))
                    for i in range(2, len(tds) - 5)
                    if tds[i].text_content().strip()
                )
                break
    t_xp_notas = (time.perf_counter() - t0) / iterations

    assert nota_bs == nota_xp == 58.0

    return resultados, {
        "notas_bs_lxml_ms": t_bs_notas * 1000,
        "notas_xpath_ms": t_xp_notas * 1000,
        "xpath_speedup_x": t_bs_notas / t_xp_notas if t_xp_notas > 0 else 0.0,
    }


def run_flow_with_parser(parser_name):
    transport = FakeSigaaTransport(http_delay_s=0.0)
    session_cls = make_session_factory(transport)
    dados_login = {"user.login": "aluno", "user.senha": "correta"}
    metrics = MetricsCollector()

    with patch("src.core.client.requests.Session", session_cls):
        auth = client.autenticar(dados_login, metrics=metrics, fase="login", parser=parser_name)
        assert auth.ok
        dados = sigaa_service.datas_sigaa(
            dados_login,
            session=auth.session,
            login_html=auth.html,
            login_url=auth.url,
            metrics=metrics,
            parser=parser_name,
        )
        # Simula atualização do painel reutilizando sessão já autenticada
        metrics_refresh = MetricsCollector()
        dados_refresh = sigaa_service.datas_sigaa(
            dados_login,
            session=auth.session,
            login_html=None,
            metrics=metrics_refresh,
            parser=parser_name,
        )
        auth.session.close()

    return dados, dados_refresh, metrics.resumo(), metrics_refresh.resumo(), transport.calls


def main():
    per_page, notas_xpath = benchmark_html_parsers(iterations=500)
    dados_hp, _, resumo_hp, _, _ = run_flow_with_parser("html.parser")
    dados_lx, dados_refresh, resumo_lx, resumo_refresh, _ = run_flow_with_parser("lxml")

    assert dados_hp == dados_lx, "Divergência entre html.parser e lxml!"
    assert dados_lx == dados_refresh, "Divergência na atualização do painel!"

    print("=== Comparação por página (500 iterações) ===")
    for pag, vals in per_page.items():
        print(
            f"{pag:16s} | html.parser: {vals['html_parser_ms']:.3f} ms | "
            f"lxml: {vals['lxml_ms']:.3f} ms | ganho: {vals['speedup_x']:.2f}x"
        )
    print(
        f"notas (bs+lxml vs lxml.html+xpath): {notas_xpath['notas_bs_lxml_ms']:.3f} ms vs "
        f"{notas_xpath['notas_xpath_ms']:.3f} ms ({notas_xpath['xpath_speedup_x']:.2f}x)"
    )

    print("\n=== Fluxo Login + 1º Carregamento ===")
    print(
        f"html.parser -> reqs={resumo_hp['total']['requests']} "
        f"| html_parse={resumo_hp['total']['html_parse_s']*1000:.3f} ms"
    )
    print(
        f"lxml        -> reqs={resumo_lx['total']['requests']} "
        f"| html_parse={resumo_lx['total']['html_parse_s']*1000:.3f} ms"
    )
    print("Fases (lxml):", json.dumps(resumo_lx["fases"], indent=2))
    print("Etapas (lxml):", json.dumps(resumo_lx["etapas"], indent=2))
    print(
        f"Atualização do painel -> reqs={resumo_refresh['total']['requests']} "
        f"| html_parse={resumo_refresh['total']['html_parse_s']*1000:.3f} ms"
    )


if __name__ == "__main__":
    main()
