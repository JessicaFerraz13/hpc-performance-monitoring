from pathlib import Path
import csv
import math
from statistics import mean, median, stdev

# Caminhos relativos ao diretorio raiz do projeto.
pasta = Path("data/processed/hpl")
arquivo_entrada = pasta / "baseline_measurements.csv"
arquivo_estatisticas = pasta / "baseline_statistics.csv"
arquivo_outliers = pasta / "baseline_outliers.csv"

quantidades_nos = [1, 2, 3]
repeticoes_esperadas = [1, 2, 3, 4, 5]


def quartil(valores, proporcao):
    # Interpolacao linear inclusiva: posicao entre 0 e n-1.
    ordenados = sorted(valores)
    posicao = (len(ordenados) - 1) * proporcao
    inferior = int(posicao)
    superior = min(inferior + 1, len(ordenados) - 1)
    fracao = posicao - inferior
    return ordenados[inferior] + fracao * (ordenados[superior] - ordenados[inferior])


def calcular_estatisticas(valores):
    media = mean(valores)
    desvio = stdev(valores)
    q1 = quartil(valores, 0.25)
    q3 = quartil(valores, 0.75)
    iqr = q3 - q1
    return {
        "media": media,
        "mediana": median(valores),
        "desvio_padrao": desvio,
        "minimo": min(valores),
        "maximo": max(valores),
        "cv_pct": 100 * desvio / media,
        "q1": q1,
        "q3": q3,
        "iqr": iqr,
        "limite_inferior": q1 - 1.5 * iqr,
        "limite_superior": q3 + 1.5 * iqr,
    }


def possivel_outlier(valor, estatisticas):
    return (valor < estatisticas["limite_inferior"] or
            valor > estatisticas["limite_superior"])


def ler_medicoes():
    grupos = {1: [], 2: [], 3: []}
    jobs = []
    with arquivo_entrada.open("r", encoding="utf-8", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        for linha in leitor:
            # Nao estabelecer um baseline a partir de dados invalidos.
            if linha["medicao_valida"] != "SIM" or linha["baseline_valido"] != "SIM":
                raise ValueError("Baseline ou medicao invalida: " + linha["job_id"])

            job_id = int(linha["job_id"])
            nos = int(linha["quantidade_nos"])
            repeticao = int(linha["repeticao"])
            processos = int(linha["processos_mpi"])
            tempo = float(linha["tempo_s"])
            gflops = float(linha["gflops"])

            if nos not in grupos or processos != 16 * nos:
                raise ValueError("Recursos inesperados no job " + str(job_id))
            if job_id in jobs:
                raise ValueError("JobID duplicado: " + str(job_id))
            if not math.isfinite(tempo) or tempo <= 0:
                raise ValueError("Tempo invalido no job " + str(job_id))
            if not math.isfinite(gflops) or gflops <= 0:
                raise ValueError("GFLOPS invalidos no job " + str(job_id))

            jobs.append(job_id)
            grupos[nos].append({
                "job_id": job_id, "repeticao": repeticao,
                "tempo_s": tempo, "gflops": gflops
            })

    # Verifica as cinco repeticoes de cada grupo, inclusive duplicidades.
    for nos in quantidades_nos:
        repeticoes = []
        for medicao in grupos[nos]:
            repeticoes.append(medicao["repeticao"])
        if sorted(repeticoes) != repeticoes_esperadas:
            raise ValueError("Repeticoes incorretas para {} no(s)".format(nos))
    return grupos


def salvar_csv(caminho, registros):
    with caminho.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(registros[0].keys()))
        escritor.writeheader()
        escritor.writerows(registros)


def main():
    grupos = ler_medicoes()
    resultados = []
    diagnosticos = []
    for nos in quantidades_nos:
        medicoes = grupos[nos]
        tempos = []
        desempenhos = []
        for medicao in medicoes:
            tempos.append(medicao["tempo_s"])
            desempenhos.append(medicao["gflops"])

        est_tempo = calcular_estatisticas(tempos)
        est_gflops = calcular_estatisticas(desempenhos)
        resumo = {"quantidade_nos": nos, "processos_mpi": 16 * nos,
                  "repeticoes": len(medicoes)}
        # Prefixos distinguem as estatisticas de tempo e GFLOPS.
        for nome in est_tempo:
            resumo["tempo_" + nome] = est_tempo[nome]
        for nome in est_gflops:
            resumo["gflops_" + nome] = est_gflops[nome]

        resumo["outliers_tempo"] = 0
        resumo["outliers_gflops"] = 0
        for medicao in medicoes:
            out_tempo = possivel_outlier(medicao["tempo_s"], est_tempo)
            out_gflops = possivel_outlier(medicao["gflops"], est_gflops)
            if out_tempo:
                resumo["outliers_tempo"] += 1
            if out_gflops:
                resumo["outliers_gflops"] += 1
            # Registra todas as medicoes; nao remove nenhum outlier.
            diagnosticos.append({
                "job_id": medicao["job_id"], "quantidade_nos": nos,
                "repeticao": medicao["repeticao"],
                "tempo_s": medicao["tempo_s"], "gflops": medicao["gflops"],
                "outlier_tempo": "SIM" if out_tempo else "NAO",
                "outlier_gflops": "SIM" if out_gflops else "NAO"
            })
        resultados.append(resumo)

    # O primeiro grupo corresponde a 1 no (16 processos MPI).
    tempo_referencia = resultados[0]["tempo_media"]
    for resumo in resultados:
        nos = resumo["quantidade_nos"]
        resumo["speedup"] = tempo_referencia / resumo["tempo_media"]
        resumo["eficiencia_pct"] = 100 * resumo["speedup"] / nos

    salvar_csv(arquivo_estatisticas, resultados)
    salvar_csv(arquivo_outliers, diagnosticos)

    for resumo in resultados:
        print("{} no(s) | {} repeticoes | {:.4f} s | {:.4f} GFLOPS | "
              "Speed-up: {:.4f} | Eficiencia: {:.2f}% | Outliers T/G: {}/{}".format(
                  resumo["quantidade_nos"], resumo["repeticoes"],
                  resumo["tempo_media"], resumo["gflops_media"],
                  resumo["speedup"], resumo["eficiencia_pct"],
                  resumo["outliers_tempo"], resumo["outliers_gflops"]))
    print("CSV de estatisticas:", arquivo_estatisticas)
    print("CSV de outliers:", arquivo_outliers)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError) as erro:
        raise SystemExit("Analise interrompida: " + str(erro))
