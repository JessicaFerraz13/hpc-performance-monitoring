#!/usr/bin/env python3
"""Gera os quatro graficos do baseline HPL."""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Caminhos relativos ao diretorio raiz do projeto.
arquivo_entrada = Path("data/processed/hpl/baseline_statistics.csv")
pasta_graficos = Path("plots/hpl")


def ler_estatisticas():
    """Le o CSV e ordena as configuracoes pelo numero de nos."""
    with arquivo_entrada.open("r", encoding="utf-8", newline="") as arquivo:
        registros = list(csv.DictReader(arquivo))

    registros.sort(key=lambda linha: int(linha["quantidade_nos"]))
    return registros


def extrair_coluna(registros, coluna):
    """Converte os valores de uma coluna em uma lista de numeros."""
    return [float(linha[coluna]) for linha in registros]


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


def salvar_grafico(figura, nome):
    """Salva a figura em PNG e libera a memoria utilizada."""
    caminho = pasta_graficos / nome
    figura.tight_layout()
    figura.savefig(str(caminho), dpi=300, bbox_inches="tight")
    plt.close(figura)
    print("Grafico gerado: {}".format(caminho))


def plotar_medias(nos, medias, titulo, eixo_y, nome):
    """Gera um grafico de medias sem barras de erro."""
    figura, eixo = configurar_grafico(nos, titulo, eixo_y)
    eixo.plot(nos, medias, "o-")
    eixo.set_ylim(bottom=0)
    salvar_grafico(figura, nome)


def plotar_escalabilidade(nos, observados, ideais, titulo, eixo_y, nome, margem):
    """Compara os resultados observados com a referencia ideal."""
    figura, eixo = configurar_grafico(nos, titulo, eixo_y)
    eixo.plot(nos, observados, "o-", label="Observado")
    eixo.plot(nos, ideais, "--", label="Ideal")

    # Reserva espaco acima do maior valor, observado ou ideal.
    limite_superior = max(max(observados), max(ideais)) + margem
    eixo.set_ylim(0, limite_superior)
    eixo.legend()
    salvar_grafico(figura, nome)


def main():
    registros = ler_estatisticas()
    nos = [int(linha["quantidade_nos"]) for linha in registros]

    # Extrai as estatisticas ja calculadas pelo analyze-hpl.py.
    tempos = extrair_coluna(registros, "tempo_media")
    gflops = extrair_coluna(registros, "gflops_media")
    speedup = extrair_coluna(registros, "speedup")
    eficiencia = extrair_coluna(registros, "eficiencia_pct")

    # Cria a pasta de saida, caso ainda nao exista.
    pasta_graficos.mkdir(parents=True, exist_ok=True)

    # 1. Tempo de execucao.
    plotar_medias(nos, tempos,
                  "HPL — Tempo de execução", "Tempo médio (s)",
                  "baseline_time.png")

    # 2. Desempenho computacional.
    plotar_medias(nos, gflops,
                  "HPL — Desempenho computacional", "Desempenho médio (GFLOPS)",
                  "baseline_gflops.png")

    # 3. Speed-up: a referencia ideal cresce linearmente com os nos.
    plotar_escalabilidade(nos, speedup, nos,
                          "HPL — Speed-up", "Speed-up",
                          "baseline_speedup.png", margem=0.2)

    # 4. Eficiencia: a referencia ideal e 100% para cada configuracao.
    eficiencia_ideal = [100.0 for n in nos]
    plotar_escalabilidade(nos, eficiencia, eficiencia_ideal,
                          "HPL — Eficiência paralela", "Eficiência (%)",
                          "baseline_efficiency.png", margem=5.0)


if __name__ == "__main__":
    main()
