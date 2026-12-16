from pathlib import Path
import argparse
import csv
import sys
from statistics import mean, median, stdev


def ler_argumentos():
    parser = argparse.ArgumentParser(description="Analisa medicoes validas do HPL.")
    parser.add_argument("--entrada", type=Path, required=True,
                        help="Arquivo CSV de medicoes.")
    parser.add_argument("--saida", type=Path, required=True,
                        help="Diretorio dos CSVs de analise.")
    parser.add_argument("--nos", type=int, nargs="+", choices=[1, 2, 3, 4],
                        required=True, help="Configuracoes de nos esperadas.")
    parser.add_argument("--repeticoes", type=int, required=True,
                        help="Quantidade de repeticoes por configuracao.")
    args = parser.parse_args()

    if len(args.nos) != len(set(args.nos)):
        parser.error("As quantidades de nos nao podem ser duplicadas.")
    if args.repeticoes < 1:
        parser.error("A quantidade de repeticoes deve ser positiva.")
    if not args.entrada.is_file() or args.entrada.suffix.lower() != ".csv":
        parser.error("A entrada deve ser um arquivo CSV existente.")
    if args.saida.exists() and not args.saida.is_dir():
        parser.error("A saida deve ser um diretorio.")

    baseline = Path(__file__).resolve().parent.parent / "data/processed/hpl/baseline"
    protegidos = {(baseline / nome).resolve() for nome in
                  ("measurements.csv", "statistics.csv", "outliers.csv")}
    for nome in ("statistics.csv", "outliers.csv"):
        destino = (args.saida / nome).resolve()
        if destino in protegidos:
            parser.error("Nao e permitido sobrescrever o baseline.")
        if destino == args.entrada.resolve():
            parser.error("Nao e permitido sobrescrever o arquivo de entrada.")

    args.nos.sort()
    return args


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
    desvio = q1 = q3 = iqr = None
    cv = limite_inferior = limite_superior = None

    if len(valores) >= 2:
        desvio = stdev(valores)
        cv = 100 * desvio / media
        q1 = quartil(valores, 0.25)
        q3 = quartil(valores, 0.75)
        iqr = q3 - q1
        limite_inferior = q1 - 1.5 * iqr
        limite_superior = q3 + 1.5 * iqr

    return {
        "media": media,
        "mediana": median(valores),
        "desvio_padrao": desvio,
        "minimo": min(valores),
        "maximo": max(valores),
        "cv_pct": cv,
        "q1": q1,
        "q3": q3,
        "iqr": iqr,
        "limite_inferior": limite_inferior,
        "limite_superior": limite_superior,
    }


def possivel_outlier(valor, estatisticas):
    return (valor < estatisticas["limite_inferior"] or
            valor > estatisticas["limite_superior"])


def ler_medicoes(arquivo_entrada, quantidades_nos, repeticoes_esperadas):
    grupos = {nos: [] for nos in quantidades_nos}
    parcial = False

    with arquivo_entrada.open("r", encoding="utf-8", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        for linha in leitor:
            if linha["conjunto_valido"] != "SIM":
                parcial = True

            # Medicoes invalidas podem conter campos numericos vazios.
            if linha["medicao_valida"] != "SIM":
                parcial = True
                continue

            job_id = int(linha["job_id"])
            nos = int(linha["quantidade_nos"])
            repeticao = int(linha["repeticao"])
            tempo = float(linha["tempo_s"])
            gflops = float(linha["gflops"])

            if nos not in grupos or repeticao not in repeticoes_esperadas:
                raise ValueError("Medicao fora da configuracao solicitada: " + str(job_id))

            grupos[nos].append({
                "job_id": job_id, "repeticao": repeticao,
                "tempo_s": tempo, "gflops": gflops
            })

    # A analise pode utilizar menos repeticoes que o planejado.
    for nos in quantidades_nos:
        if len(grupos[nos]) != len(repeticoes_esperadas):
            parcial = True

    return grupos, parcial


def salvar_csv(caminho, registros):
    with caminho.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(registros[0].keys()),
                                  lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(registros)


def main():
    args = ler_argumentos()
    repeticoes_esperadas = range(1, args.repeticoes + 1)
    arquivo_estatisticas = args.saida / "statistics.csv"
    arquivo_outliers = args.saida / "outliers.csv"

    print("[ANALYZE] Iniciando analise")
    print("[ANALYZE] Arquivo de entrada:", args.entrada)
    print("[ANALYZE] Configuracoes de nos:", args.nos)
    print("[ANALYZE] Repeticoes esperadas:", args.repeticoes)

    try:
        grupos, parcial = ler_medicoes(args.entrada, args.nos, repeticoes_esperadas)
    except (ValueError, KeyError, OSError, csv.Error) as erro:
        print("[ANALYZE] Analise interrompida:", erro, file=sys.stderr)
        return 1

    if parcial:
        print("[ANALYZE] Aviso: conjunto experimental incompleto ou com medições invalidas.")
        print("[ANALYZE] Apenas medicoes validas serao utilizadas.")

    resultados = []
    diagnosticos = []
    for nos in args.nos:
        medicoes = grupos[nos]
        quantidade = len(medicoes)
        print("[ANALYZE] {} no(s): {}/{} medicoes validas".format(
            nos, quantidade, args.repeticoes))

        if not medicoes:
            print("[ANALYZE] Configuracao de {} no(s) omitida.".format(nos))
            continue

        tempos = []
        desempenhos = []
        for medicao in medicoes:
            tempos.append(medicao["tempo_s"])
            desempenhos.append(medicao["gflops"])

        est_tempo = calcular_estatisticas(tempos)
        est_gflops = calcular_estatisticas(desempenhos)
        resumo = {"quantidade_nos": nos, "processos_mpi": 16 * nos,
                  "repeticoes": quantidade}
        # Prefixos distinguem as estatisticas de tempo e GFLOPS.
        for nome in est_tempo:
            resumo["tempo_" + nome] = est_tempo[nome]
        for nome in est_gflops:
            resumo["gflops_" + nome] = est_gflops[nome]

        avaliar_outliers = quantidade >= 5
        resumo["outliers_tempo"] = 0 if avaliar_outliers else None
        resumo["outliers_gflops"] = 0 if avaliar_outliers else None

        for medicao in medicoes:
            if avaliar_outliers:
                out_tempo = possivel_outlier(medicao["tempo_s"], est_tempo)
                out_gflops = possivel_outlier(medicao["gflops"], est_gflops)
                if out_tempo:
                    resumo["outliers_tempo"] += 1
                if out_gflops:
                    resumo["outliers_gflops"] += 1
                classificacao_tempo = "SIM" if out_tempo else "NAO"
                classificacao_gflops = "SIM" if out_gflops else "NAO"
            else:
                classificacao_tempo = classificacao_gflops = "NAO_AVALIADO"

            # Registra todas as medicoes validas; nao remove nenhum outlier.
            diagnosticos.append({
                "job_id": medicao["job_id"], "quantidade_nos": nos,
                "repeticao": medicao["repeticao"],
                "tempo_s": medicao["tempo_s"], "gflops": medicao["gflops"],
                "outlier_tempo": classificacao_tempo,
                "outlier_gflops": classificacao_gflops
            })
        resultados.append(resumo)

    if not resultados:
        print("[ANALYZE] Nenhuma medicao valida disponivel.", file=sys.stderr)
        return 1

    # Utiliza somente a referencia de um no da propria rodada.
    tempo_referencia = None
    for resumo in resultados:
        if resumo["quantidade_nos"] == 1:
            tempo_referencia = resumo["tempo_media"]
            break

    if tempo_referencia is None:
        print("[ANALYZE] Sem referencia de 1 no: speed-up e eficiencia nao calculados.")

    for resumo in resultados:
        nos = resumo["quantidade_nos"]
        resumo["speedup"] = None
        resumo["eficiencia_pct"] = None
        if tempo_referencia is not None:
            resumo["speedup"] = tempo_referencia / resumo["tempo_media"]
            resumo["eficiencia_pct"] = 100 * resumo["speedup"] / nos

    try:
        args.saida.mkdir(parents=True, exist_ok=True)
        salvar_csv(arquivo_estatisticas, resultados)
        salvar_csv(arquivo_outliers, diagnosticos)
    except OSError as erro:
        print("[ANALYZE] Erro ao gravar CSV:", erro, file=sys.stderr)
        return 3

    for resumo in resultados:
        mensagem = "[ANALYZE] {} no(s) | {} repeticoes | {:.4f} s | {:.4f} GFLOPS".format(
            resumo["quantidade_nos"], resumo["repeticoes"],
            resumo["tempo_media"], resumo["gflops_media"])
        if resumo["speedup"] is not None:
            mensagem += " | Speed-up: {:.4f} | Eficiencia: {:.2f}%".format(
                resumo["speedup"], resumo["eficiencia_pct"])
        if resumo["outliers_tempo"] is not None:
            mensagem += " | Outliers T/G: {}/{}".format(
                resumo["outliers_tempo"], resumo["outliers_gflops"])
        else:
            mensagem += " | Outliers T/G: NAO_AVALIADO"
        print(mensagem)

    print("[ANALYZE] CSV de estatisticas:", arquivo_estatisticas)
    print("[ANALYZE] CSV de outliers:", arquivo_outliers)
    if parcial:
        print("[ANALYZE] Analise parcial concluida.")
    else:
        print("[ANALYZE] Analise concluida.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
