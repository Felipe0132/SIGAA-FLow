import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import requests

import src.core.client as client
from src.core.metrics import MetricsCollector
import src.parsers.turmas_parser as turmas_parser
import src.services.sigaa_service as sigaa_service
from tests import fixtures
from tests.benchmark_parsers import FakeResponse, FakeSigaaTransport, make_session_factory


class TestSigaaFlowOptimization(unittest.TestCase):
    def test_sem_autenticacao_duplicada_e_contagem_de_requisicoes(self):
        transport = FakeSigaaTransport()
        session_cls = make_session_factory(transport)
        metrics = MetricsCollector()
        dados_login = {"user.login": "aluno", "user.senha": "correta"}

        with patch("src.core.client.requests.Session", session_cls):
            auth = client.autenticar(dados_login, metrics=metrics, fase="login")
            self.assertTrue(auth.ok)
            self.assertIsNotNone(auth.session)

            dados = sigaa_service.datas_sigaa(
                dados_login,
                session=auth.session,
                login_html=auth.html,
                login_url=auth.url,
                metrics=metrics,
            )
            auth.session.close()
            self.assertTrue(auth.session.closed)

        resumo = metrics.resumo()
        # Login: 1 GET verTelaLogin.do + 1 POST logar.do = 2
        self.assertEqual(resumo["fases"]["login"]["requests"], 2)
        # Dashboard: 1 GET discente + (4*4 + 1) turmas + 1 GET saldo_ru = 19 (sem 2 reqs extras de login)
        self.assertEqual(resumo["fases"]["dashboard"]["requests"], 19)
        self.assertEqual(resumo["total"]["requests"], 21)
        self.assertEqual(resumo["etapas"]["login_page"]["requests"], 1)
        self.assertEqual(resumo["etapas"]["login_submit"]["requests"], 1)
        self.assertEqual(dados["nome"], fixtures.ESTUDANTE_NOME)
        self.assertEqual(dados["saldo"], "14")

    def test_tarefas_com_menu_reordenado_e_sem_botao_enviar(self):
        turma = fixtures.AVA_PAGES_POR_TURMA["TURMA_HASH_001"]
        menu = turma["menu"].replace(">Enquetes</a>", ">Enquetes</a><a>Outro item</a>")
        pagina = turma["tarefas"].replace('<a href="#" title="Enviar tarefa">Enviar</a>', '')
        dados_login = {"user.login": "aluno", "user.senha": "correta"}
        for html, erro in [(pagina, False), (menu, True)]:
            with self.subTest(erro=erro), patch.dict(turma, menu=menu, tarefas=html), patch(
                "src.core.client.requests.Session", make_session_factory(FakeSigaaTransport())
            ):
                dados = sigaa_service.datas_sigaa(dados_login)
                materia = dados["data_materias"][fixtures.TURMAS_SPEC[0]["nome"]]
                self.assertEqual(materia["tarefas_erro"], erro)
                if erro:
                    self.assertEqual(materia["tarefas"], {})
                else:
                    self.assertTrue(materia["tarefas"]["Lista de Árvores Balanceadas"][1])
                    self.assertFalse(materia["tarefas"]["Trabalho Prático Grafos"][1])

    def test_tarefas_de_turmas_diferentes_na_mesma_coleta(self):
        turmas = fixtures.AVA_PAGES_POR_TURMA
        pagina_a = """<table><tr><th>Título</th><th>Período</th></tr>
            <tr><td>Relatório A</td><td>de 01/01/2099 às 10h00 a 10/01/2099 às 23h59</td></tr></table>"""
        pagina_b = """<table><tr><th>Período de Entrega</th><th>Tarefa</th></tr>
            <tr><td>de 01/01/2099 às 10:00 até 12/01/2099 às 18:30</td>
            <td>Lista B</td><td><a title="Visualizar Tarefa Enviada/Corrigida">Ver</a></td></tr></table>"""
        with patch.dict(turmas["TURMA_HASH_001"], tarefas=pagina_a), patch.dict(
            turmas["TURMA_HASH_002"], tarefas=pagina_b
        ), patch("src.core.client.requests.Session", make_session_factory(FakeSigaaTransport())):
            dados = sigaa_service.datas_sigaa({"user.login": "aluno", "user.senha": "correta"})
        materias = dados["data_materias"]
        a, b = [materias[t["nome"]] for t in fixtures.TURMAS_SPEC[:2]]
        self.assertEqual(a["tarefas"], {"Relatório A": ["10/01/2099 às 23h59", False]})
        self.assertEqual(b["tarefas"], {"Lista B": ["12/01/2099 às 18h30", True]})
        self.assertFalse(a["tarefas_erro"])
        self.assertFalse(b["tarefas_erro"])

    def test_status_individual_pelo_ultimo_icone(self):
        from datetime import datetime
        from src.parsers.tarefas_parser import get_tarefas_detalhado

        pagina = """<fieldset><legend>Tarefas Individuais</legend><table>
            <tr><th>Título</th><th>Período de Entrega</th><th>Envios</th><th></th><th></th></tr>
            <tr><td>Entregue</td><td>a 06/12/2026 às 23h59</td><td>2</td>
                <td class="icon"></td><td class="icon"><img src="note.png"></td></tr>
            <tr><td>Pendente</td><td>a 06/12/2026 às 23h59</td><td>7</td>
                <td class="icon"><img src="enviar_tarefa.png"></td><td class="icon"></td></tr>
            </table></fieldset>"""
        url = "https://sig.cefetmg.br/sigaa/ava/index.jsf"
        params = {"option_tarefas": {"onclick": "'formMenu:tarefas'"},
                  "url_atual": url, "view_state": "teste"}
        with patch("src.parsers.tarefas_parser._request", return_value=FakeResponse(pagina, url)):
            tarefas, erro = get_tarefas_detalhado(params, None, agora=datetime(2026, 12, 3))
        self.assertFalse(erro)
        self.assertEqual(tarefas, {"Entregue": ["06/12/2026 às 23h59", True],
                                   "Pendente": ["06/12/2026 às 23h59", False]})

    def test_paridade_campo_a_campo_html_parser_vs_lxml(self):
        dados_login = {"user.login": "aluno", "user.senha": "correta"}

        resultados = {}
        for parser_name in ("html.parser", "lxml"):
            transport = FakeSigaaTransport()
            session_cls = make_session_factory(transport)
            with patch("src.core.client.requests.Session", session_cls):
                auth = client.autenticar(dados_login, parser=parser_name)
                self.assertTrue(auth.ok)
                resultados[parser_name] = sigaa_service.datas_sigaa(
                    dados_login,
                    session=auth.session,
                    login_html=auth.html,
                    login_url=auth.url,
                    parser=parser_name,
                )
                auth.session.close()

        hp = resultados["html.parser"]
        lx = resultados["lxml"]
        self.assertEqual(hp, lx)

        materias = lx["data_materias"]
        # Nenhuma disciplina pode desaparecer
        self.assertEqual(len(materias), 5)
        self.assertEqual(
            list(materias.keys()),
            [spec["nome"] for spec in fixtures.TURMAS_SPEC],
        )

        # 1. Disciplina com notas, faltas e tarefas futuras (passada ignorada)
        alg = materias["ALGORITMOS E ESTRUTURAS DE DADOS II"]
        self.assertAlmostEqual(alg["notas_atual"], 58.0)
        self.assertEqual(alg["total_aulas"], 60)
        self.assertEqual(alg["total_faltas"], 5)
        self.assertFalse(alg["tarefas_erro"])
        self.assertEqual(len(alg["tarefas"]), 2)
        self.assertTrue(alg["tarefas"]["Lista de Árvores Balanceadas"][1])
        self.assertFalse(alg["tarefas"]["Trabalho Prático Grafos"][1])
        self.assertNotIn("Exercício Diagnóstico", alg["tarefas"])

        # 2. Disciplina válida sem tarefas futuras
        calc = materias["CALCULO DIFERENCIAL E INTEGRAL II"]
        self.assertAlmostEqual(calc["notas_atual"], 45.0)
        self.assertEqual(calc["total_aulas"], 90)
        self.assertEqual(calc["total_faltas"], 2)
        self.assertEqual(calc["tarefas"], {})
        self.assertFalse(calc["tarefas_erro"])

        # 3. Disciplina com notas ausentes (None) e sem tarefas
        arq = materias["ARQUITETURA DE COMPUTADORES"]
        self.assertIsNone(arq["notas_atual"])
        self.assertEqual(arq["total_aulas"], 60)
        self.assertEqual(arq["total_faltas"], 0)
        self.assertEqual(arq["tarefas"], {})
        self.assertFalse(arq["tarefas_erro"])

        # 4. Disciplina com erro inesperado ao ler tarefas -> tarefas_erro=True
        bd = materias["BANCO DE DADOS"]
        self.assertAlmostEqual(bd["notas_atual"], 68.5)
        self.assertEqual(bd["total_aulas"], 60)
        self.assertEqual(bd["total_faltas"], 1)
        self.assertEqual(bd["tarefas"], {})
        self.assertTrue(bd["tarefas_erro"])

        # 5. Disciplina sem formMenu -> continua presente no painel
        eng = materias["ENGENHARIA DE SOFTWARE"]
        self.assertIsNone(eng["notas_atual"])
        self.assertEqual(eng["total_aulas"], 0)
        self.assertEqual(eng["total_faltas"], 0)
        self.assertEqual(eng["tarefas"], {})
        self.assertTrue(eng["tarefas_erro"])

    def test_senha_incorreta(self):
        transport = FakeSigaaTransport()
        session_cls = make_session_factory(transport)
        dados_invalidos = {"user.login": "aluno", "user.senha": "errada"}

        with patch("src.core.client.requests.Session", session_cls):
            auth = client.autenticar(dados_invalidos)
            self.assertFalse(auth.ok)
            self.assertIsNone(auth.session)
            self.assertFalse(client.teste_login(dados_invalidos))

    def test_atualizacao_do_painel_reutiliza_sessao_sem_login(self):
        transport = FakeSigaaTransport()
        session_cls = make_session_factory(transport)
        dados_login = {"user.login": "aluno", "user.senha": "correta"}

        with patch("src.core.client.requests.Session", session_cls):
            auth = client.autenticar(dados_login)
            self.assertTrue(auth.ok)
            transport.calls.clear()

            metrics = MetricsCollector()
            dados_refresh = sigaa_service.datas_sigaa(
                dados_login,
                session=auth.session,
                login_html=None,
                metrics=metrics,
            )
            auth.session.close()

        self.assertEqual(len(dados_refresh["data_materias"]), 5)
        self.assertEqual(dados_refresh["nome"], fixtures.ESTUDANTE_NOME)
        self.assertEqual(metrics.resumo()["total"]["requests"], 19)
        self.assertTrue(all("logar.do" not in u and "verTelaLogin" not in u for _, u in transport.calls))

    def test_sessao_expirada_reautentica_uma_vez(self):
        expiracoes_restantes = [1]

        class ExpiringTransport(FakeSigaaTransport):
            def handle(self, method, url, data=None, **kwargs):
                if "discente.jsf" in url and method.lower() == "get" and expiracoes_restantes[0] > 0:
                    expiracoes_restantes[0] -= 1
                    self.calls.append((method.upper(), url))
                    return FakeResponse(
                        fixtures.HTML_SESSAO_EXPIRADA,
                        "https://sig.cefetmg.br/sigaa/verTelaLogin.do",
                    )
                return super().handle(method, url, data=data, **kwargs)

        transport = ExpiringTransport()
        session_cls = make_session_factory(transport)
        dados_login = {"user.login": "aluno", "user.senha": "correta"}

        with patch("src.core.client.requests.Session", session_cls):
            auth = client.autenticar(dados_login)
            self.assertTrue(auth.ok)
            dados = sigaa_service.datas_sigaa(
                dados_login,
                session=auth.session,
                login_html=auth.html,
                login_url=auth.url,
            )
            auth.session.close()

        self.assertEqual(len(dados["data_materias"]), 5)
        self.assertEqual(expiracoes_restantes[0], 0)

    def test_sessao_expirada_propaga_se_reautenticacao_falhar(self):
        class AlwaysExpiredTransport(FakeSigaaTransport):
            def handle(self, method, url, data=None, **kwargs):
                if "discente.jsf" in url and method.lower() == "get":
                    self.calls.append((method.upper(), url))
                    return FakeResponse(
                        fixtures.HTML_SESSAO_EXPIRADA,
                        "https://sig.cefetmg.br/sigaa/verTelaLogin.do",
                    )
                return super().handle(method, url, data=data, **kwargs)

        transport = AlwaysExpiredTransport()
        session_cls = make_session_factory(transport)

        with patch("src.core.client.requests.Session", session_cls):
            auth = client.autenticar({"user.login": "aluno", "user.senha": "correta"})
            self.assertTrue(auth.ok)
            with self.assertRaises(client.SessaoExpiradaError):
                sigaa_service.datas_sigaa(
                    {"user.login": "aluno", "user.senha": "errada_depois"},
                    session=auth.session,
                    login_html=auth.html,
                    login_url=auth.url,
                )
            auth.session.close()

    def test_preservacao_ordem_jsf_e_campos_ocultos(self):
        captured_posts = []

        class InspectingTransport(FakeSigaaTransport):
            def handle(self, method, url, data=None, **kwargs):
                if method.lower() == "post" and data is not None:
                    captured_posts.append((url, dict(data)))
                return super().handle(method, url, data=data, **kwargs)

        transport = InspectingTransport()
        session_cls = make_session_factory(transport)
        dados_login = {"user.login": "aluno", "user.senha": "correta"}

        with patch("src.core.client.requests.Session", session_cls):
            auth = client.autenticar(dados_login)
            captured_posts.clear()
            sigaa_service.datas_sigaa(
                dados_login,
                session=auth.session,
                login_html=auth.html,
                login_url=auth.url,
            )
            auth.session.close()

        # Primeira turma: abrir turma -> notas -> frequencia -> tarefas
        abrir_url, abrir_data = captured_posts[0]
        self.assertIn("discente.jsf", abrir_url)
        self.assertEqual(abrir_data["frontEndIdTurma"], "TURMA_HASH_001")
        self.assertEqual(abrir_data["javax.faces.ViewState"], "j_id2")

        notas_url, notas_data = captured_posts[1]
        freq_url, freq_data = captured_posts[2]
        tar_url, tar_data = captured_posts[3]
        for url_ava, payload in ((notas_url, notas_data), (freq_url, freq_data), (tar_url, tar_data)):
            self.assertIn("ava/index.jsf", url_ava)
            self.assertEqual(payload["formMenu"], "formMenu")
            self.assertEqual(payload["javax.faces.ViewState"], "j_id11")
            self.assertEqual(payload["formMenu:j_id_jsp_311393315_69"], "")
            self.assertEqual(payload["formMenu:j_id_jsp_311393315_92"], "")
            self.assertEqual(payload["formMenu:hidden_1"], "v1")

    def test_validacao_portal_discente(self):
        ok_full, _ = turmas_parser.validar_portal_discente(
            fixtures.HTML_PORTAL_DISCENTE,
            "https://sig.cefetmg.br/sigaa/portais/discente/discente.jsf",
        )
        ok_wrong_url, _ = turmas_parser.validar_portal_discente(
            fixtures.HTML_PORTAL_INCOMPLETO,
            "https://sig.cefetmg.br/sigaa/logar.do",
        )
        self.assertTrue(ok_full)
        self.assertFalse(ok_wrong_url)

    def test_metricas_nao_expoem_dados_sensiveis(self):
        transport = FakeSigaaTransport()
        session_cls = make_session_factory(transport)
        metrics = MetricsCollector()
        dados_login = {"user.login": "usuario_secreto", "user.senha": "senha_super_secreta"}

        class CustomTransport(FakeSigaaTransport):
            def handle(self, method, url, data=None, **kwargs):
                if "logar.do" in url and method.lower() == "post":
                    return FakeResponse(
                        fixtures.HTML_PORTAL_DISCENTE,
                        "https://sig.cefetmg.br/sigaa/portais/discente/discente.jsf",
                    )
                return super().handle(method, url, data=data, **kwargs)

        with patch("src.core.client.requests.Session", make_session_factory(CustomTransport())):
            auth = client.autenticar(dados_login, metrics=metrics, fase="login")
            sigaa_service.datas_sigaa(
                dados_login,
                session=auth.session,
                login_html=auth.html,
                login_url=auth.url,
                metrics=metrics,
            )
            auth.session.close()

        texto = json.dumps(metrics.resumo(), ensure_ascii=False)
        for segredo in ("usuario_secreto", "senha_super_secreta", "JSESSIONID", "j_id11", fixtures.ESTUDANTE_NOME):
            self.assertNotIn(segredo, texto)


if __name__ == "__main__":
    unittest.main()
