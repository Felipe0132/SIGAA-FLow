import math


def limite_de_faltas(total_aulas):
    """Calcula o limite de 25% de faltas permitido para a carga horária."""
    if total_aulas is None:
        return 0
    try:
        valor = float(total_aulas)
    except (TypeError, ValueError):
        return 0
    if valor <= 0:
        return 0
    return math.floor(valor * 0.25)


def formatar_nota(nota):
    """Formata a nota numérica com duas casas decimais ou retorna traço quando ausente."""
    if not isinstance(nota, bool) and isinstance(nota, (int, float)):
        return f"{nota:.2f}"
    return str(nota) if nota is not None else "—"


def preparar_dashboard(dados_sigaa):
    """Prepara todos os indicadores, flags e listas do painel a partir dos dados brutos do SIGAA."""
    dados = dados_sigaa or {}
    nome = " ".join(str(dados.get("nome") or "Estudante").split()) or "Estudante"

    saldo_bruto = dados.get("saldo")
    try:
        saldo_valor = int(str(saldo_bruto).strip()) if saldo_bruto is not None else None
    except (TypeError, ValueError):
        saldo_valor = None

    saldo_disponivel = saldo_valor is not None
    if saldo_valor is None:
        saldo_display = "Indisponível"
    elif abs(saldo_valor) == 1:
        saldo_display = f"{saldo_valor} vez"
    else:
        saldo_display = f"{saldo_valor} vezes"

    saldo_nota = (
        "Saldo disponível no SIGAA"
        if saldo_disponivel
        else "Não foi possível localizar o saldo do RU no SIGAA."
    )

    materias_brutas = dados.get("data_materias") or {}
    disciplinas = []

    for materia_nome, materia in materias_brutas.items():
        total_aulas = int(materia.get("total_aulas") or 0)
        total_faltas = int(materia.get("total_faltas") or 0)
        limite = limite_de_faltas(total_aulas)
        faltas_restantes = max(limite - total_faltas, 0)
        faltas_excedidas = max(total_faltas - limite, 0)

        if limite > 0:
            percentual_faltas = round(min((total_faltas / limite) * 100.0, 100.0), 1)
        elif total_faltas > 0:
            percentual_faltas = 100.0
        else:
            percentual_faltas = 0.0

        atencao_faltas = bool(limite > 0 and (total_faltas / limite) >= 0.25)
        risco_alto_faltas = bool(
            (limite > 0 and (total_faltas / limite) >= 0.75) or faltas_excedidas > 0
        )

        nota_bruta = materia.get("notas_atual")
        sem_nota = nota_bruta is None
        nota_formatada = formatar_nota(nota_bruta)

        tarefas_brutas = materia.get("tarefas") or {}
        tarefas = []
        for nome_tarefa, info in tarefas_brutas.items():
            prazo = info[0] if isinstance(info, (list, tuple)) and len(info) > 0 else ""
            enviada = bool(info[1]) if isinstance(info, (list, tuple)) and len(info) > 1 else False
            tarefas.append(
                {
                    "nome": str(nome_tarefa),
                    "prazo": str(prazo),
                    "enviada": enviada,
                }
            )

        tarefas_pendentes = sum(1 for item in tarefas if not item["enviada"])
        tem_pendencias = tarefas_pendentes > 0
        tarefas_erro = bool(materia.get("tarefas_erro", False))

        if tarefas_erro and not tarefas:
            task_state = "error"
        elif tarefas_erro and tarefas:
            task_state = "partial"
        elif not tarefas:
            task_state = "empty"
        else:
            task_state = "ok"

        disciplinas.append(
            {
                "nome": str(materia_nome),
                "total_aulas": total_aulas,
                "total_faltas": total_faltas,
                "limite_faltas": limite,
                "faltas_restantes": faltas_restantes,
                "faltas_excedidas": faltas_excedidas,
                "percentual_faltas": percentual_faltas,
                "atencao_faltas": atencao_faltas,
                "risco_alto_faltas": risco_alto_faltas,
                "nota_bruta": nota_bruta,
                "nota_formatada": nota_formatada,
                "sem_nota": sem_nota,
                "tarefas": tarefas,
                "total_tarefas": len(tarefas),
                "tarefas_pendentes": tarefas_pendentes,
                "tem_pendencias": tem_pendencias,
                "tarefas_erro": tarefas_erro,
                "task_state": task_state,
            }
        )

    total_disciplinas = len(disciplinas)
    disciplinas_com_nota = sum(1 for item in disciplinas if not item["sem_nota"])
    total_tarefas = sum(item["total_tarefas"] for item in disciplinas)
    total_pendentes = sum(item["tarefas_pendentes"] for item in disciplinas)

    if total_tarefas == 0:
        tarefas_nota = "Nenhuma tarefa futura"
    elif total_pendentes == 0:
        tarefas_nota = "Todas enviadas"
    elif total_pendentes == 1:
        tarefas_nota = "1 ainda não enviada"
    else:
        tarefas_nota = f"{total_pendentes} ainda não enviadas"

    filter_counts = {
        "all": total_disciplinas,
        "pending": sum(1 for item in disciplinas if item["tem_pendencias"]),
        "attendance": sum(1 for item in disciplinas if item["atencao_faltas"]),
        "no_grade": sum(1 for item in disciplinas if item["sem_nota"]),
    }

    return {
        "nome": nome,
        "saldo_valor": saldo_valor,
        "saldo_disponivel": saldo_disponivel,
        "saldo_display": saldo_display,
        "saldo_nota": saldo_nota,
        "disciplinas": disciplinas,
        "total_disciplinas": total_disciplinas,
        "total_disciplinas_nota": (
            "Matérias carregadas"
            if total_disciplinas != 1
            else "Matéria carregada"
        ),
        "disciplinas_com_nota": disciplinas_com_nota,
        "total_tarefas": total_tarefas,
        "total_tarefas_formatado": f"{total_tarefas:02d}",
        "total_pendentes": total_pendentes,
        "tarefas_nota": tarefas_nota,
        "filter_counts": filter_counts,
    }
