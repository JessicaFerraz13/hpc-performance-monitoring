#!/usr/bin/env python3
"""Gera os graficos disponiveis de uma rodada HPL."""

import argparse
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def ler_argumentos():
    parser = argparse.ArgumentParser(description="Gera graficos de desempenho do HPL.")
    parser.add_argument("--entrada", type=Path, required=True,
                        help="Arquivo CSV de estatisticas.")
    parser.add_argument("--saida", type=Path, required=True,
                        help="Diretorio dos graficos.")
    args = parser.parse_args()

    if not args.entrada.is_file() or args.entrada.suffix.lower() != ".csv":
        parser.error("A entrada deve ser um arquivo CSV existente.")
    if args.saida.exists() and not args.saida.is_dir():
        parser.error("A saida deve ser um diretorio.")

    baseline = Path(__file__).resolve().parent.parent / "plots/hpl/baseline"
    nomes = ("time.png", "gflops.png", "speedup.png", "efficiency.png")
    protegidos = {(baseline / nome).resolve() for nome in nomes}
    if args.saida.resolve() == baseline.resolve():
        parser.error("Nao e permitido sobrescrever os graficos do baseline.")
    for nome in nomes:
        destino = (args.saida / nome).resolve()
        if destino in protegidos:
            parser.error("Nao e permitido sobrescrever os graficos do baseline.")
        if destino == args.entrada.resolve():
            parser.error("Nao e permitido sobrescrever o arquivo de entrada.")
    return args


def ler_estatisticas(arquivo_entrada):
    """Le o CSV e ordena as configuracoes pelo numero de nos."""
    with arquivo_entrada.open("r", encoding="utf-8", newline="") as arquivo:
        registros = list(csv.DictReader(arquivo))

    registros.sort(key=lambda linha: int(linha["quantidade_nos"]))
    return registros


def extrair_coluna(registros, coluna):
    """Converte os valores numericos e preserva os campos vazios."""
    return [float(linha[coluna]) if linha[coluna] != "" else None
            for linha in registros]


def configurar_grafico(nos, titulo, eixo_y):
    """Cria uma figura e aplica a configuracao comum dos graficos."""
    figura, eixo = plt.subplots(figsize=(7, 4.5))
    eixo.set_title(titulo)
    eixo.set_xlabel("Número de nós")
    eixo.set_ylabel(eixo_y)
    eixo.set_xticks(nos)
    eixo.grid(True, linestyle="--", alpha=0.3)
    eixo.set_axisbelow(True)
    return figura, eixo


def salvar_grafico(figura, pasta_graficos, nome):
    """Salva a figura em PNG e libera a memoria utilizada."""
    caminho = pasta_graficos / nome
    try:
        figura.tight_layout()
        figura.savefig(str(caminho), dpi=300, bbox_inches="tight")
    finally:
        plt.close(figura)
    print("[PLOT] Grafico gerado: {}".format(caminho))


def plotar_medias(nos, medias, titulo, eixo_y, pasta_graficos, nome):
    """Gera um grafico de medias sem barras de erro."""
    figura, eixo = configurar_grafico(nos, titulo, eixo_y)
    eixo.plot(nos, medias, "o-")
    eixo.set_ylim(bottom=0)
    salvar_grafico(figura, pasta_graficos, nome)


def plotar_escalabilidade(nos, observados, ideais, titulo, eixo_y,
                          pasta_graficos, nome, margem):
    """Compara os resultados observados com a referencia ideal."""
    figura, eixo = configurar_grafico(nos, titulo, eixo_y)
    eixo.plot(nos, observados, "o-", label="Observado")
    eixo.plot(nos, ideais, "--", label="Ideal")

    # Ignora valores indisponiveis ao calcular o limite do eixo Y.
    limite_superior = max(max(v for v in observados if v is not None),
                          max(ideais)) + margem
    eixo.set_ylim(0, limite_superior)
    eixo.legend()
    salvar_grafico(figura, pasta_graficos, nome)


def main():
    args = ler_argumentos()
    print("[PLOT] Iniciando geracao dos graficos")
    print("[PLOT] Arquivo de entrada:", args.entrada)

    try:
        registros = ler_estatisticas(args.entrada)
        if not registros:
            raise ValueError("Nenhuma estatistica disponivel.")
        nos = [int(linha["quantidade_nos"]) for linha in registros]
        tempos = extrair_coluna(registros, "tempo_media")
        gflops = extrair_coluna(registros, "gflops_media")
        speedup = extrair_coluna(registros, "speedup")
        eficiencia = extrair_coluna(registros, "eficiencia_pct")
        if None in tempos or None in gflops:
            raise ValueError("Medias de tempo ou GFLOPS ausentes.")
    except (ValueError, TypeError, KeyError, OSError, csv.Error) as erro:
        print("[PLOT] Geracao interrompida:", erro, file=sys.stderr)
        return 1

    print("[PLOT] Configuracoes disponiveis:", nos)
    gerados = 0
    try:
        args.saida.mkdir(parents=True, exist_ok=True)

        # 1. Tempo de execucao.
        plotar_medias(nos, tempos,
                      "HPL — Tempo de execução", "Tempo médio (s)",
                      args.saida, "time.png")
        gerados += 1

        # 2. Desempenho computacional.
        plotar_medias(nos, gflops,
                      "HPL — Desempenho computacional", "Desempenho médio (GFLOPS)",
                      args.saida, "gflops.png")
        gerados += 1

        # 3. Speed-up: a referencia ideal cresce linearmente com os nos.
        if any(valor is not None for valor in speedup):
            plotar_escalabilidade(nos, speedup, nos,
                                  "HPL — Speed-up", "Speed-up",
                                  args.saida, "speedup.png", margem=0.2)
            gerados += 1
        else:
            print("[PLOT] Speed-up indisponivel. Grafico omitido.")

        # 4. Eficiencia: a referencia ideal e 100% para cada configuracao.
        if any(valor is not None for valor in eficiencia):
            eficiencia_ideal = [100.0 for n in nos]
            plotar_escalabilidade(nos, eficiencia, eficiencia_ideal,
                                  "HPL — Eficiência paralela", "Eficiência (%)",
                                  args.saida, "efficiency.png", margem=5.0)
            gerados += 1
        else:
            print("[PLOT] Eficiencia indisponivel. Grafico omitido.")
    except OSError as erro:
        print("[PLOT] Erro ao gravar grafico:", erro, file=sys.stderr)
        return 3

    print("[PLOT] Graficos gerados: {}/4".format(gerados))
    print("[PLOT] Geracao concluida.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
