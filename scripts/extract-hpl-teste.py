#!/usr/bin/env python3

import csv
import re
from pathlib import Path
from collections import Counter


# Definir os caminhos do projeto
PROJECT_DIR = Path(__file__).resolve().parents[1]
INPUT_DIR = PROJECT_DIR / "data/raw/hpl/baseline"
OUTPUT_DIR = PROJECT_DIR / "data/processed/hpl"
OUTPUT_FILE = OUTPUT_DIR / "baseline_measurements_teste.csv"


# Expressao regular para numeros decimais e cientificos
NUMBER = r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?"


# Extrair uma informacao obrigatoria do log
def extract(text, pattern):
    matches = re.findall(pattern, text, re.MULTILINE)

    if len(matches) != 1:
        raise ValueError(
            "Esperava exatamente uma ocorrencia: " + pattern
        )

    return matches[0]


# Extrair um campo identificado por um rotulo
def field(text, label):
    pattern = r"^" + re.escape(label) + r":[ \t]*(.+)$"
    return extract(text, pattern).strip()


# Extrair um temporizador interno do HPL
def timer(text, name):
    pattern = (
        r"Max aggregated wall time[ \t]+"
        + re.escape(name)
        + r"[ \t]+(?:\.[ \t]*)+:[ \t]*("
        + NUMBER
        + r")"
    )

    return float(extract(text, pattern))


# Processar um par de arquivos .out e .err
def parse_log(path):

    text = path.read_text()
    error_path = path.with_suffix(".err")

    if not error_path.is_file():
        raise ValueError("Arquivo .err correspondente ausente")

    error_text = error_path.read_text()

    # Identificacao da execucao
    job_id = int(field(text, "JobID"))
    job_name = field(text, "Nome do job")

    nodes = int(field(text, "Quantidade de nos"))
    ranks = int(field(text, "Processos MPI"))
    ranks_per_node = int(field(text, "Processos por no"))

    repetition = int(
        extract(job_name, r"-r(\d+)$")
    )

    # Resultado principal do HPL
    result_pattern = (
        r"^(W\S+)[ \t]+(\d+)[ \t]+(\d+)"
        r"[ \t]+(\d+)[ \t]+(\d+)[ \t]+("
        + NUMBER
        + r")[ \t]+("
        + NUMBER
        + r")[ \t]*$"
    )

    variant, n, nb, p, q, time_s, gflops = extract(
        text, result_pattern
    )

    # Validacao numerica
    residual, status = extract(
        text,
        r"^.*=[ \t]*(" + NUMBER
        + r")[ \t]+\.+[ \t]+(PASSED|FAILED)[ \t]*$"
    )

    # Checksums
    spack_hash = extract(
        text,
        r"^Checksum do ambiente Spack:\n([a-f0-9]{64})"
    )

    config_hash = extract(
        text,
        r"^Checksum da configuracao HPL:\n([a-f0-9]{64})"
    )

    # Verificar consistencia dos recursos
    if job_id != int(path.stem.split("-")[-1]):
        raise ValueError("JobID inconsistente")

    if ranks != nodes * ranks_per_node:
        raise ValueError("Quantidade de ranks inconsistente")

    if int(p) * int(q) != ranks:
        raise ValueError("Grade MPI inconsistente")

    # Extrair registros de afinidade do arquivo .err
    bindings = re.findall(
        r"^\[([^:\]]+):\d+\] MCW rank (\d+) "
        r"bound to socket (\d+)\[core (\d+)\[",
        error_text,
        re.MULTILINE
    )

    bound_ranks = {int(b[1]) for b in bindings}
    bound_cores = {(b[0], b[2], b[3]) for b in bindings}
    host_counts = Counter(b[0] for b in bindings)

    binding_ok = (
        len(bindings) == ranks
        and bound_ranks == set(range(ranks))
        and len(bound_cores) == ranks
        and len(host_counts) == nodes
        and all(
            count == ranks_per_node
            for count in host_counts.values()
        )
    )

    # Consolidar os dados em um dicionario
    return {
        "job_id": job_id,
        "job_name": job_name,
        "repetition": repetition,
        "start_utc": field(text, "Data inicial"),
        "end_utc": field(text, "Data final"),
        "nodes": nodes,
        "nodelist": field(text, "Nos"),
        "mpi_ranks": ranks,
        "ranks_per_node": ranks_per_node,
        "n": int(n),
        "nb": int(nb),
        "p": int(p),
        "q": int(q),
        "pmap": extract(text, r"^PMAP\s*:\s*(.+)$"),
        "variant": variant,
        "tcp_interface": field(
            text, "Interface BTL TCP include"
        ),
        "tcp_exclude": field(
            text, "Interface BTL TCP exclude"
        ),
        "oob_interface": field(
            text, "Interface OOB TCP include"
        ),
        "omp_threads": int(field(text, "Threads OpenMP")),
        "openblas_threads": int(field(text, "Threads OpenBLAS")),
        "mpi_version": extract(
            text, r"^mpirun \(Open MPI\) (.+)$"
        ),
        "time_s": float(time_s),
        "gflops": float(gflops),
        "rfact_s": timer(text, "rfact"),
        "pfact_s": timer(text, "pfact"),
        "mxswp_s": timer(text, "mxswp"),
        "update_s": timer(text, "update"),
        "laswp_s": timer(text, "laswp"),
        "up_tr_sv_s": timer(text, "up tr sv"),
        "residual": float(residual),
        "status": status,
        "binding_status": "OK" if binding_ok else "CHECK",
        "config_sha256": config_hash,
        "spack_sha256": spack_hash,
        "config_file": field(text, "Configuracao"),
        "executable": field(text, "Executavel HPL"),
        "out_file": str(path.relative_to(PROJECT_DIR)),
        "err_file": str(error_path.relative_to(PROJECT_DIR))
    }


# Localizar todos os arquivos de resultados
def main():

    files = sorted(
        INPUT_DIR.glob("hpl-*.out"),
        key=lambda path: int(path.stem.split("-")[-1])
    )

    if not files:
        raise SystemExit("Nenhum arquivo HPL encontrado.")

    rows = []

    # Extrair os dados de cada execucao
    for path in files:
        try:
            row = parse_log(path)
            rows.append(row)

            print(
                "Job {}: {} nos | {} s | {} GFLOPS | {} | Binding: {}".format(
                    row["job_id"],
                    row["nodes"],
                    row["time_s"],
                    row["gflops"],
                    row["status"],
                    row["binding_status"]
                )
            )

        except (ValueError, OSError) as error:
            raise SystemExit(
                "Erro em {}: {}".format(path.name, error)
            )

    # Verificar repeticoes duplicadas
    keys = [(r["nodes"], r["repetition"]) for r in rows]

    if len(keys) != len(set(keys)):
        raise SystemExit("Foram encontradas repeticoes duplicadas.")

    # Criar o diretorio dos dados processados
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Escrever primeiro em um arquivo temporario
    temp_file = OUTPUT_FILE.with_suffix(".csv.tmp")

    with temp_file.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys())
        )

        writer.writeheader()
        writer.writerows(rows)

    # Substituir o CSV somente apos concluir a escrita
    temp_file.replace(OUTPUT_FILE)

    print()
    print("Total de registros:", len(rows))
    print("Arquivo gerado:", OUTPUT_FILE)

    print("\nRepeticoes por quantidade de nos:")

    for nodes, count in sorted(
        Counter(r["nodes"] for r in rows).items()
    ):
        print("{} no(s): {} repeticoes".format(nodes, count))


if __name__ == "__main__":
    main()
