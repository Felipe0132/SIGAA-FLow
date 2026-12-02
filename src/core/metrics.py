from collections import defaultdict


class MetricsCollector:
    """Coleta contagens de requisições e durações por fase e etapa, sem dados sensíveis."""

    def __init__(self):
        self._por_fase = defaultdict(self._nova_entrada)
        self._por_etapa = defaultdict(self._nova_entrada)

    @staticmethod
    def _nova_entrada():
        return {"requests": 0, "http_wait_s": 0.0, "html_parse_s": 0.0}

    def registrar_http(self, fase, etapa, duracao_s):
        """Registra uma requisição HTTP e seu tempo de espera pelo servidor."""
        valor = max(0.0, float(duracao_s))
        if fase:
            entrada_fase = self._por_fase[str(fase)]
            entrada_fase["requests"] += 1
            entrada_fase["http_wait_s"] += valor
        if etapa:
            entrada_etapa = self._por_etapa[str(etapa)]
            entrada_etapa["requests"] += 1
            entrada_etapa["http_wait_s"] += valor

    def registrar_html(self, fase, etapa, duracao_s):
        """Registra o tempo de processamento de HTML."""
        valor = max(0.0, float(duracao_s))
        if fase:
            self._por_fase[str(fase)]["html_parse_s"] += valor
        if etapa:
            self._por_etapa[str(etapa)]["html_parse_s"] += valor

    @staticmethod
    def _formatar_bloco(bloco):
        http_s = bloco["http_wait_s"]
        html_s = bloco["html_parse_s"]
        return {
            "requests": bloco["requests"],
            "http_wait_s": http_s,
            "html_parse_s": html_s,
            "total_measured_s": http_s + html_s,
        }

    def resumo(self):
        """Retorna um dicionário seguro contendo apenas contagens e durações."""
        fases = {k: self._formatar_bloco(v) for k, v in self._por_fase.items()}
        etapas = {k: self._formatar_bloco(v) for k, v in self._por_etapa.items()}
        total_req = sum(v["requests"] for v in self._por_fase.values())
        total_http = sum(v["http_wait_s"] for v in self._por_fase.values())
        total_html = sum(v["html_parse_s"] for v in self._por_fase.values())
        return {
            "total": {
                "requests": total_req,
                "http_wait_s": total_http,
                "html_parse_s": total_html,
                "total_measured_s": total_http + total_html,
            },
            "fases": fases,
            "etapas": etapas,
        }
