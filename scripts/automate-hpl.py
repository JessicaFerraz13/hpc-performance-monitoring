#!/usr/bin/env python3
"""Automacao das rodadas experimentais do HPL."""

import argparse
import csv
import re
import subprocess
import sys
import tempfile
import logging

from pathlib import Path
from datetime import datetime, timezone


def ler_argumentos():
    """Interpreta e valida os argumentos do usuario."""

    parser = argparse.ArgumentParser(
        description="Automatiza rodadas experimentais do HPL."
    )

    parser.add_argument(
        "--nos",
        type=int,
        nargs="+",
        choices=[1, 2, 3, 4],
        required=True,
        help="Quantidades de nos."
    )

    parser.add_argument(
        "--repeticoes",
        type=int,
        required=True,
        help="Quantidade de repeticoes por configuracao."
    )

    parser.add_argument(
        "--pasta",
        default="monitoring",
        help="Nome da pasta base da rodada (padrao: monitoring)."
    )

    args = parser.parse_args()

    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", args.pasta):
        parser.error("A pasta deve ser um nome simples, com letras, numeros, hifens ou underscores.")

    if len(args.nos) != len(set(args.nos)):
        parser.error("As quantidades de nos nao podem ser duplicadas.")

    if args.repeticoes < 1:
        parser.error("A quantidade de repeticoes deve ser positiva.")

    args.nos.sort()

    return args


def selecionar_nos(quantidade):
    """Retorna os nos de referencia da configuracao."""

    configuracoes = {
        1: "n002",
        2: "n002,n003",
        3: "n002,n003,n004",
        4: "n001,n002,n003,n004"
    }

    return configuracoes[quantidade]


def consultar_estados():
    """Consulta os estados dos nos na particao all."""

    resultado = subprocess.run(
        ["sinfo", "-N", "-h", "-p", "all", "-o", "%N %T"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        timeout=15
    )

    if resultado.returncode != 0:
        raise RuntimeError(
            "Falha na consulta ao Slurm: " + resultado.stderr.strip()
        )

    estados = {}

    for linha in resultado.stdout.splitlines():
        if not linha.strip():
            continue

        no, estado = linha.split()
        estados[no] = estado.lower()

    if not estados:
        raise RuntimeError("Nenhum no retornado pelo Slurm.")

    return estados


def verificar_disponibilidade(nodelist, estados):
    """Identifica os nos que impedem a submissao do job."""

    estados_permitidos = {
        "idle",
        "allocated",
        "allocated+",
        "mixed",
        "completing"
    }

    impedimentos = []

    for no in nodelist.split(","):
        estado = estados.get(no, "desconhecido")

        if estado not in estados_permitidos:
            impedimentos.append("{} ({})".format(no, estado))

    return impedimentos


def criar_diretorios(pasta):
    """Cria os diretorios exclusivos da rodada experimental."""

    projeto = Path(__file__).resolve().parent.parent

    raw_base = projeto / "data/raw/hpl" / pasta
    processed_base = projeto / "data/processed/hpl" / pasta
    plots_base = projeto / "plots/hpl" / pasta

    raw_base.mkdir(parents=True, exist_ok=True)

    prefixo = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%SZ-"
    )

    raw_dir = Path(tempfile.mkdtemp(
        prefix=prefixo,
        dir=str(raw_base)
    ))

    rodada = raw_dir.name

    processed_dir = processed_base / rodada
    plots_dir = plots_base / rodada

    processed_dir.mkdir(parents=True, exist_ok=False)
    plots_dir.mkdir(parents=True, exist_ok=False)

    return rodada, raw_dir, processed_dir, plots_dir


def configurar_log(raw_dir):
    """Configura o registro de mensagens da rodada."""

    logging.basicConfig(
        level=logging.INFO,
        format="[AUTOMATE] %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(
                str(raw_dir / "round.log"),
                mode="x",
                encoding="utf-8"
            )
        ]
    )


def submeter_job(quantidade, nodelist, tasks, job_name, raw_dir):
    """Submete um job HPL e aguarda sua conclusao."""

    projeto = Path(__file__).resolve().parent.parent

    comando = [
        "sbatch",
        "--wait",
        "--parsable",
        "--job-name={}".format(job_name),
        "--nodes={}".format(quantidade),
        "--nodelist={}".format(nodelist),
        "--ntasks={}".format(tasks),
        "--output={}".format(raw_dir / "hpl-%j.out"),
        "--error={}".format(raw_dir / "hpl-%j.err"),
        str(projeto / "scripts/run-hpl.sh")
    ]

    resultado = subprocess.run(
        comando,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        cwd=str(projeto)
    )

    return resultado


def executar_script(nome, argumentos):
    """Executa um script Python e registra suas saidas no log da rodada."""

    projeto = Path(__file__).resolve().parent.parent
    comando = [sys.executable, "-u", str(projeto / "scripts" / nome)]
    comando += [str(argumento) for argumento in argumentos]

    logging.info("Iniciando %s.", nome)

    resultado = subprocess.run(
        comando,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        cwd=str(projeto)
    )

    if resultado.stdout:
        logging.info("Saida de %s:\n%s", nome,
                     resultado.stdout.rstrip("\n"))

    logging.info("Codigo de retorno de %s: %d", nome, resultado.returncode)

    return resultado.returncode


def processar_resultados(args, raw_dir, processed_dir, plots_dir):
    """Integra extracao, analise e graficos, inclusive em rodadas parciais."""

    if not any(raw_dir.glob("hpl-*.out")):
        logging.warning("Nenhum arquivo HPL encontrado. Pos-processamento omitido.")
        return 1

    measurements = processed_dir / "measurements.csv"
    statistics = processed_dir / "statistics.csv"
    outliers = processed_dir / "outliers.csv"

    parametros = ["--nos"] + [str(no) for no in args.nos]
    parametros += ["--repeticoes", str(args.repeticoes)]

    extracao = executar_script("extract-hpl.py", [
        "--entrada", raw_dir,
        "--saida", measurements
    ] + parametros)

    if extracao not in (0, 1) or not measurements.is_file():
        logging.error("Extracao nao produziu um CSV utilizavel. Analise omitida.")
        return 3

    logging.info("Arquivo gerado: %s", measurements)

    # O extrator pode gerar um CSV mesmo quando nenhuma medicao e valida.
    with measurements.open("r", encoding="utf-8", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        if not leitor.fieldnames or "medicao_valida" not in leitor.fieldnames:
            logging.error("CSV de medicoes sem a coluna medicao_valida.")
            return 3
        tem_validas = any(linha["medicao_valida"] == "SIM" for linha in leitor)

    if not tem_validas:
        logging.warning("Nenhuma medicao valida. Analise e graficos omitidos.")
        return 1

    analise = executar_script("analyze-hpl.py", [
        "--entrada", measurements,
        "--saida", processed_dir
    ] + parametros)

    if analise != 0 or not statistics.is_file() or not outliers.is_file():
        logging.error("Analise nao concluida. Geracao de graficos omitida.")
        return 3

    logging.info("Arquivo gerado: %s", statistics)
    logging.info("Arquivo gerado: %s", outliers)

    graficos = executar_script("plot-hpl.py", [
        "--entrada", statistics,
        "--saida", plots_dir
    ])

    if graficos != 0:
        logging.error("Falha na geracao dos graficos. CSVs preservados.")
        return 3

    # Speed-up e eficiencia podem nao existir sem a referencia de um no.
    for nome in ("time.png", "gflops.png"):
        if not (plots_dir / nome).is_file():
            logging.error("Grafico obrigatorio ausente: %s", nome)
            return 3

    for caminho in sorted(plots_dir.glob("*.png")):
        logging.info("Arquivo gerado: %s", caminho)

    logging.info("Pos-processamento concluido.")
    return extracao


def main():
    args = ler_argumentos()

    total = len(args.nos) * args.repeticoes

    try:
        rodada, raw_dir, processed_dir, plots_dir = criar_diretorios(args.pasta)
        configurar_log(raw_dir)

    except OSError as erro:
        print("[AUTOMATE] Erro ao preparar armazenamento:", erro,
              file=sys.stderr)
        return 3

    logging.info("Iniciando rodada experimental.")
    logging.info("Rodada: %s", rodada)
    logging.info("Pasta base: %s", args.pasta)

    logging.info(
        "Data inicial: %s",
        datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    )

    logging.info("Diretorio de dados brutos: %s", raw_dir)
    logging.info("Diretorio de dados processados: %s", processed_dir)
    logging.info("Diretorio de graficos: %s", plots_dir)

    logging.info("Configuracoes: %s", args.nos)
    logging.info("Repeticoes por configuracao: %d", args.repeticoes)
    logging.info("Medicoes planejadas: %d", total)

    sucessos = 0
    falhas = 0
    omitidas = 0
    codigo = 0

    try:
        for repeticao in range(1, args.repeticoes + 1):
            for quantidade in args.nos:

                nodelist = selecionar_nos(quantidade)
                tasks = quantidade * 16

                job_name = "hpl-{}-{}n-r{}".format(
                    args.pasta, quantidade, repeticao
                )

                logging.info("Preparando: %s", job_name)

                estados = consultar_estados()

                logging.info(
                    "Estados dos nos: %s",
                    ", ".join(
                        "{}={}".format(no, estado)
                        for no, estado in sorted(estados.items())
                    )
                )

                impedimentos = verificar_disponibilidade(
                    nodelist, estados
                )

                if impedimentos:
                    logging.warning(
                        "%s | OMITIDO | %s",
                        job_name, ", ".join(impedimentos)
                    )

                    omitidas += 1
                    continue

                logging.info(
                    "%s | Nos: %s | MPI: %d",
                    job_name, nodelist, tasks
                )

                logging.info("Submetendo job e aguardando conclusao.")

                resultado = submeter_job(
                    quantidade,
                    nodelist,
                    tasks,
                    job_name,
                    raw_dir
                )

                job_id = resultado.stdout.strip().split(";")[0]

                if resultado.stderr.strip():
                    logging.warning(
                        "Saida de erro do sbatch: %s",
                        resultado.stderr.strip()
                    )

                if not job_id.isdigit():
                    raise RuntimeError(
                        "JobID nao identificado. Retorno: {}. Saida: {}".format(
                            resultado.returncode,
                            resultado.stdout.strip()
                        )
                    )

                if resultado.returncode == 0:
                    sucessos += 1

                    logging.info(
                        "%s | JobID: %s | SUCESSO | Retorno: %d",
                        job_name, job_id, resultado.returncode
                    )

                else:
                    falhas += 1

                    logging.error(
                        "%s | JobID: %s | FALHA | Retorno: %d",
                        job_name, job_id, resultado.returncode
                    )

    except (OSError, subprocess.TimeoutExpired,
            RuntimeError, ValueError) as erro:

        logging.error("Automacao interrompida: %s", erro)
        codigo = 1

    except KeyboardInterrupt:
        logging.warning("Automacao interrompida pelo usuario.")
        logging.warning("Verifique se existe algum job ativo no Slurm.")
        codigo = 130

    sem_resultado = total - sucessos - falhas - omitidas

    logging.info("Medicoes planejadas: %d", total)
    logging.info("Medicoes com sucesso: %d", sucessos)
    logging.info("Medicoes com falha: %d", falhas)
    logging.info("Medicoes omitidas: %d", omitidas)
    logging.info("Medicoes sem resultado: %d", sem_resultado)

    processamento = 0

    if codigo == 0:
        try:
            processamento = processar_resultados(
                args, raw_dir, processed_dir, plots_dir
            )

        except (OSError, ValueError, csv.Error) as erro:
            logging.error("Falha no pos-processamento: %s", erro)
            processamento = 3

        except KeyboardInterrupt:
            logging.warning("Pos-processamento interrompido pelo usuario.")
            codigo = 130
    else:
        logging.warning("Pos-processamento omitido: rodada interrompida.")

    logging.info(
        "Data final: %s",
        datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    )

    if codigo != 0:
        logging.error("Rodada interrompida.")
        return codigo

    if processamento == 3:
        logging.error("Rodada concluida com falha no pos-processamento.")
        return 3

    if falhas or omitidas or processamento == 1:
        logging.warning("Rodada concluida com pendencias.")
        return 1

    logging.info("Rodada concluida com sucesso.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
