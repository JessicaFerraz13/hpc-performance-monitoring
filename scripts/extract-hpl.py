from pathlib import Path
import argparse
import csv
import math
import re
import sys
from datetime import datetime
from collections import Counter

# Rótulos do cabeçalho e nomes das colunas do CSV.
campos = {
    "Data inicial": "data_inicial",
    "Data final": "data_final",
    "JobID": "job_id",
    "Nos": "nos",
    "Quantidade de nos": "quantidade_nos",
    "Processos MPI": "processos_mpi",
    "Processos por no": "processos_por_no",
    "Nome do job": "nome_job",
    "Interface BTL TCP include": "btl_tcp_include",
    "Interface BTL TCP exclude": "btl_tcp_exclude",
    "Interface OOB TCP include": "oob_tcp_include",
    "Threads OpenMP": "threads_openmp",
    "Threads OpenBLAS": "threads_openblas",
    "Configuracao": "configuracao",
    "Executavel HPL": "executavel_hpl",
}

# Parâmetros complementares do HPL.
parametros = [
    "PMAP", "PFACT", "NBMIN", "NDIV", "RFACT", "BCAST",
    "DEPTH", "SWAP", "L1", "U", "EQUIL", "ALIGN"
]

# Operações com tempos internos registrados pelo HPL.
operacoes = ["rfact", "pfact", "mxswp", "update", "laswp", "up tr sv"]

colunas = list(campos.values())
colunas += ["repeticao", "versao_mpi", "versao_hpl",
            "checksum_spack", "checksum_hpl"]
colunas += ["N", "NB", "P", "Q", "tempo_s", "gflops", "variante"]
colunas += parametros
for op in operacoes:
    colunas.append("tempo_" + op.replace(" ", "_") + "_s")
colunas += ["limite_residuo", "residuo", "resultado", "arquivo_out", "arquivo_err",
            "registros_binding", "outras_linhas_stderr", "mensagens_stderr",
            "binding_valido", "stderr_sem_mensagens", "diagnostico_binding"]

# Colunas de validacao e diagnostico.
colunas += ["medicao_valida", "diagnostico_medicao", "conjunto_valido"]
colunas += ["conjunto_completo", "avisos_medicao"]

# Condicoes experimentais de referencia do baseline.
configuracao_esperada = {
    "N": 32768, "NB": 128, "P": 4,
    "processos_por_no": 16, "threads_openmp": 1,
    "threads_openblas": 1, "PMAP": "Column-major process mapping",
    "limite_residuo": 16.0
}

# Campos complementares sao extraidos, mas sua ausencia nao invalida a medicao.
tempos_internos = ["tempo_" + op.replace(" ", "_") + "_s" for op in operacoes]
campos_opcionais = ["configuracao", "executavel_hpl"] + [
    campo for campo in parametros if campo != "PMAP"
] + tempos_internos

campos_obrigatorios = [
    campo for campo in campos.values() if campo not in campos_opcionais
] + [
    "repeticao", "versao_mpi", "versao_hpl", "checksum_spack",
    "checksum_hpl", "N", "NB", "P", "Q", "tempo_s", "gflops",
    "variante", "limite_residuo", "residuo", "resultado", "PMAP"
]

def ler_argumentos():
    parser = argparse.ArgumentParser(
        description="Extrair e validar resultados do HPL."
    )

    parser.add_argument("--entrada", type=Path, required=True)

    parser.add_argument("--saida", type=Path, required=True)

    parser.add_argument("--nos", type=int, nargs="+",
                        choices=[1, 2, 3, 4], required=True)

    parser.add_argument("--repeticoes", type=int, required=True)

    args = parser.parse_args()

    raiz_projeto = Path(__file__).resolve().parent.parent

    saida_baseline = raiz_projeto / "data/processed/hpl/baseline/measurements.csv"

    if args.saida.resolve() == saida_baseline.resolve():
        parser.error("Nao e permitido sobrescrever o baseline.")

    if len(set(args.nos)) != len(args.nos):
        parser.error("Nao repita quantidades de nos.")

    if args.repeticoes <= 0:
        parser.error("A quantidade de repeticoes deve ser positiva.")

    if not args.entrada.is_dir():
        parser.error("Diretorio de entrada inexistente ou invalido: "
                     + str(args.entrada))

    if args.saida.is_dir():
        parser.error("O caminho de saida nao pode ser um diretorio.")

    if args.saida.parent.exists() and not args.saida.parent.is_dir():
        parser.error("O caminho pai da saida nao e um diretorio.")

    if args.saida.suffix.lower() != ".csv":
        parser.error("O arquivo de saida deve ter extensao .csv.")

    args.nos.sort()

    return args

# Formato de binding utilizado pelo Open MPI no ambiente do projeto.
padrao_binding = re.compile(
    r"\[([^:\]]+):\d+\] MCW rank (\d+) bound to socket (\d+)"
    r"\[core (\d+)\[hwt [^\[\]]+\]\]"
)


def validar_err(arquivo_err, dados, nos_esperados):
    dados["binding_valido"] = "NAO_VERIFICADO"
    dados["stderr_sem_mensagens"] = "NAO_VERIFICADO"
    if not arquivo_err.is_file():
        dados["diagnostico_binding"] = "Arquivo .err ausente"
        return

    dados["arquivo_err"] = arquivo_err.name
    try:
        linhas = arquivo_err.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as erro:
        dados["diagnostico_binding"] = "Falha na leitura do .err: " + str(erro)
        return

    ranks = set()
    cores = set()
    processos_por_no = Counter()
    mensagens = []
    problemas = []
    quantidade_binding = 0

    for linha in linhas:
        linha = linha.strip()
        if not linha:
            continue

        if "MCW rank " not in linha or " bound to " not in linha:
            mensagens.append(linha)
            continue

        quantidade_binding += 1
        descricao = linha.split(": ", 1)[0]
        registro = padrao_binding.fullmatch(descricao)
        if registro is None:
            problemas.append("Binding fora do formato esperado: " + linha)
            continue

        no, rank, socket, core = registro.groups()
        ranks.add(int(rank))
        cores.add((no, int(socket), int(core)))
        processos_por_no[no] += 1

    dados["registros_binding"] = quantidade_binding
    dados["outras_linhas_stderr"] = len(mensagens)
    dados["mensagens_stderr"] = " | ".join(mensagens)
    dados["stderr_sem_mensagens"] = "SIM" if not mensagens else "NAO"

    # A quantidade de nos ja foi validada em validar_medicao.
    if nos_esperados is None:
        problemas.append("Binding nao verificado: quantidade de nos indisponivel ou inesperada")
    else:
        por_no_esperado = configuracao_esperada["processos_por_no"]
        total_esperado = nos_esperados * por_no_esperado

        if ranks != set(range(total_esperado)):
            problemas.append("Ranks diferentes dos esperados")
        if quantidade_binding != total_esperado:
            problemas.append("Quantidade de registros de binding incorreta")
        if len(cores) != total_esperado:
            problemas.append("Quantidade incorreta de cores distintos")
        if len(processos_por_no) != nos_esperados:
            problemas.append("Quantidade de nos incorreta")
        for no, quantidade in processos_por_no.items():
            if quantidade != por_no_esperado:
                problemas.append("Quantidade de processos incorreta em " + no)

        dados["binding_valido"] = "SIM" if not problemas else "NAO"

    dados["diagnostico_binding"] = " | ".join(problemas)


def registrar(dados, problemas, coluna, valor):
    if coluna in dados:
        problemas.append("Campo duplicado: " + coluna)
    else:
        dados[coluna] = valor


def extrair_resultado(arquivo_out, problemas):
    dados = {"arquivo_out": arquivo_out.name}
    try:
        linhas = arquivo_out.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as erro:
        problemas.append("Falha na leitura do .out: " + str(erro))
        linhas = []

    lendo_parametros = False

    for i, linha in enumerate(linhas):
        linha = linha.strip()
        if not linha:
            continue

        # Delimita a secao de parametros efetivamente utilizados.
        if linha.startswith("The following parameter values will be used:"):
            lendo_parametros = True
            continue
        if lendo_parametros and linha.startswith("---"):
            lendo_parametros = False
            continue

        # Cabecalho e parametros no formato chave: valor.
        if ":" in linha:
            chave, valor = linha.split(":", 1)
            chave = chave.strip()
            valor = valor.strip()
            if chave in campos:
                registrar(dados, problemas, campos[chave], valor)
                continue
            if lendo_parametros and chave in parametros:
                registrar(dados, problemas, chave, valor)
                continue

        if linha.startswith("mpirun (Open MPI)"):
            registrar(dados, problemas, "versao_mpi", linha.split()[-1])
            continue
        if linha.startswith("HPLinpack ") and "--" in linha:
            registrar(dados, problemas, "versao_hpl", linha.split()[1])
            continue

        # Os checksums estao na linha seguinte ao rotulo.
        if linha == "Checksum do ambiente Spack:" and i + 1 < len(linhas):
            partes = linhas[i + 1].split()
            if partes:
                registrar(dados, problemas, "checksum_spack", partes[0])
            continue
        if linha == "Checksum da configuracao HPL:" and i + 1 < len(linhas):
            partes = linhas[i + 1].split()
            if partes:
                registrar(dados, problemas, "checksum_hpl", partes[0])
            continue

        # Linha final de desempenho.
        partes = linha.split()
        if len(partes) == 7 and linha.startswith(("WC", "WR")):
            for coluna, valor in zip(
                    ["variante", "N", "NB", "P", "Q", "tempo_s", "gflops"], partes):
                registrar(dados, problemas, coluna, valor)
            continue

        if "Max aggregated wall time " in linha:
            for op in operacoes:
                if "Max aggregated wall time " + op + " " in linha:
                    coluna = "tempo_" + op.replace(" ", "_") + "_s"
                    registrar(dados, problemas, coluna, linha.split(":")[-1].strip())
                    break
            continue

        if linha.startswith("- Computational tests pass if scaled residuals"):
            registrar(dados, problemas, "limite_residuo", linha.split()[-1])
            continue

        if linha.startswith("||Ax-b||") and "=" in linha:
            partes = linha.split("=", 1)[1].split()
            if partes:
                registrar(dados, problemas, "residuo", partes[0])
                registrar(dados, problemas, "resultado", partes[-1])
            else:
                problemas.append("Linha de residuo incompleta")
            continue

    # Identifica a repeticao pelo ultimo trecho do nome do job.
    repeticao = dados.get("nome_job", "").split("-")[-1]
    if repeticao.startswith("r") and repeticao[1:].isdigit():
        dados["repeticao"] = int(repeticao[1:])

    return dados


def validar_medicao(dados, problemas, arquivo_err, quantidades_nos, repeticoes_esperadas):
    # Campos essenciais ausentes invalidam a medicao.
    avisos = []
    for coluna in campos_opcionais:
        if dados.get(coluna) in (None, ""):
            avisos.append("Campo complementar ausente: " + coluna)

    for coluna in campos_obrigatorios:
        if dados.get(coluna) in (None, ""):
            problemas.append("Campo ausente: " + coluna)

    # Centraliza a conversao e a validacao dos campos numericos.
    # Valores invalidos sao tratados sem interromper as demais medicoes.
    inteiros = ["job_id", "repeticao", "quantidade_nos", "processos_mpi",
                "processos_por_no", "threads_openmp", "threads_openblas",
                "N", "NB", "P", "Q"]
    reais_positivos = ["tempo_s", "gflops", "limite_residuo"]
    reais_nao_negativos = ["residuo"] + tempos_internos

    numeros_validos = set()
    for coluna in inteiros + reais_positivos + reais_nao_negativos:
        if coluna not in dados or dados[coluna] == "":
            continue
        try:
            if coluna in inteiros:
                valor = int(dados[coluna])
            else:
                valor = float(dados[coluna])
            if not math.isfinite(valor) or valor < 0:
                raise ValueError("Numero invalido")
            if coluna not in reais_nao_negativos and valor == 0:
                raise ValueError("Numero deve ser positivo")
            dados[coluna] = valor
            numeros_validos.add(coluna)
        except (ValueError, OverflowError):
            valor_invalido = repr(dados[coluna])
            if coluna in tempos_internos:
                avisos.append("Tempo interno invalido: " + coluna + " = " + valor_invalido)
            else:
                problemas.append("Valor numerico invalido: " + coluna + " = " + valor_invalido)
            dados[coluna] = ""

    # Datas: ausencia ja foi registrada acima.
    if dados.get("data_inicial") and dados.get("data_final"):
        try:
            inicio = datetime.strptime(dados["data_inicial"], "%Y-%m-%dT%H:%M:%SZ")
            fim = datetime.strptime(dados["data_final"], "%Y-%m-%dT%H:%M:%SZ")
            if fim < inicio:
                problemas.append("Data final anterior a data inicial")
        except ValueError:
            problemas.append("Datas invalidas")

    # Verifica apenas o formato dos checksums presentes.
    for coluna in ["checksum_spack", "checksum_hpl"]:
        valor = dados.get(coluna, "")
        if valor and (len(valor) != 64 or any(c not in "0123456789abcdefABCDEF" for c in valor)):
            problemas.append("Checksum invalido: " + coluna)

    # Usa os numeros ja convertidos; nao repete conversoes ou erros de ausencia.
    if "job_id" in numeros_validos:
        if dados["arquivo_out"] != "hpl-{}.out".format(dados["job_id"]):
            problemas.append("JobID diferente do nome do arquivo")

    if {"quantidade_nos", "processos_mpi", "processos_por_no"} <= numeros_validos:
        if dados["processos_mpi"] != dados["quantidade_nos"] * dados["processos_por_no"]:
            problemas.append("MPI diferente de nos x processos por no")

    if {"P", "Q", "processos_mpi"} <= numeros_validos:
        if dados["P"] * dados["Q"] != dados["processos_mpi"]:
            problemas.append("P x Q diferente da quantidade de processos MPI")

    for coluna, esperado in configuracao_esperada.items():
        if coluna in inteiros + reais_positivos and coluna not in numeros_validos:
            continue
        if dados.get(coluna) not in (None, "") and dados[coluna] != esperado:
            problemas.append("Configuracao diferente da esperada: " + coluna)

    nos = dados.get("quantidade_nos")
    if nos not in quantidades_nos:
        problemas.append("Quantidade de nos fora do conjunto esperado")
        nos = None
    if dados.get("repeticao") not in repeticoes_esperadas:
        problemas.append("Repeticao fora do conjunto esperado")

    if dados.get("resultado") != "PASSED":
        problemas.append("Validacao numerica do HPL nao aprovada")
    if {"residuo", "limite_residuo"} <= numeros_validos:
        if dados["residuo"] >= dados["limite_residuo"]:
            problemas.append("Residuo fora do limite")

    # A expectativa de binding deriva dos nos validados e dos 16 processos/no.
    validar_err(arquivo_err, dados, nos)
    if dados["binding_valido"] != "SIM":
        problemas.append("Binding nao aprovado; confira diagnostico_binding")
    if dados["stderr_sem_mensagens"] != "SIM":
        problemas.append("Confira o arquivo .err")

    dados["avisos_medicao"] = " | ".join(avisos)


def validar_conjunto(resultados, problemas_por_medicao,
                     quantidades_nos, repeticoes_esperadas):
    contagem = Counter(
        (dados.get("quantidade_nos"), dados.get("repeticao"))
        for dados in resultados
    )
    esperadas = Counter(
        (nos, repeticao) for nos in quantidades_nos
        for repeticao in repeticoes_esperadas
    )
    conjunto_completo = contagem == esperadas

    for chave, quantidade in esperadas.items():
        if contagem[chave] < quantidade:
            print("[EXTRACT] Medicao ausente:", chave)

    for chave, quantidade in contagem.items():
        if chave not in esperadas:
            print("[EXTRACT] Medicao inesperada:", chave)
        elif quantidade > esperadas[chave]:
            print("[EXTRACT] Medicao duplicada:", chave)

    # Classifica todas as medicoes, inclusive repeticoes duplicadas.
    for dados in resultados:
        problemas = problemas_por_medicao[dados["arquivo_out"]]
        chave = (dados.get("quantidade_nos"), dados.get("repeticao"))
        if contagem[chave] > 1:
            problemas.append("Repeticao duplicada")

        dados["medicao_valida"] = "SIM" if not problemas else "NAO"
        dados["diagnostico_medicao"] = " | ".join(problemas)

        if dados["medicao_valida"] == "NAO":
            print("[EXTRACT] Medicao invalida:", dados["arquivo_out"], dados["diagnostico_medicao"])

    conjunto_valido = conjunto_completo and all(
        dados["medicao_valida"] == "SIM" for dados in resultados
    )

    for dados in resultados:
        dados["conjunto_valido"] = "SIM" if conjunto_valido else "NAO"
        dados["conjunto_completo"] = "SIM" if conjunto_completo else "NAO"

    validas = sum(dados["medicao_valida"] == "SIM" for dados in resultados)
    com_avisos = sum(bool(dados["avisos_medicao"]) for dados in resultados)

    print("[EXTRACT] Medicoes encontradas:", len(resultados))
    print("[EXTRACT] Medicoes validas:", validas)
    print("[EXTRACT] Medicoes invalidas:", len(resultados) - validas)
    print("[EXTRACT] Medicoes com avisos:", com_avisos)
    print("[EXTRACT] Conjunto completo:", "SIM" if conjunto_completo else "NAO")
    print("[EXTRACT] Conjunto valido:", "SIM" if conjunto_valido else "NAO")

    return conjunto_valido


def main():
    args = ler_argumentos()

    quantidades_nos = args.nos
    repeticoes_esperadas = list(range(1, args.repeticoes + 1))

    print("[EXTRACT] Iniciando extracao")
    print("[EXTRACT] Diretorio de entrada:", args.entrada)
    print("[EXTRACT] Configuracoes de nos:", quantidades_nos)
    print("[EXTRACT] Repeticoes:", args.repeticoes)
    print("[EXTRACT] Medicoes esperadas:", len(quantidades_nos) * args.repeticoes)

    # Localiza os arquivos .out em ordem de nome.
    arquivos = sorted(args.entrada.glob("hpl-*.out"))

    resultados = []
    problemas_por_medicao = {}

    # Extrai e valida cada medicao individualmente.
    for arquivo_out in arquivos:
        problemas = []

        dados = extrair_resultado(arquivo_out, problemas)

        validar_medicao(
            dados, problemas, arquivo_out.with_suffix(".err"),
            quantidades_nos, repeticoes_esperadas
        )

        resultados.append(dados)
        problemas_por_medicao[arquivo_out.name] = problemas

    # Valida o conjunto experimental.
    conjunto_valido = validar_conjunto(
        resultados, problemas_por_medicao,
        quantidades_nos, repeticoes_esperadas
    )

    # Cria o diretorio de saida e gera o CSV.
    try:
        args.saida.parent.mkdir(parents=True, exist_ok=True)

        with open(args.saida, "w", encoding="utf-8", newline="") as arquivo:
            escritor = csv.DictWriter(arquivo, fieldnames=colunas, lineterminator="\n")
            escritor.writeheader()
            escritor.writerows(resultados)

    except OSError as erro:
        print("[EXTRACT] Erro ao gravar CSV:", erro, file=sys.stderr)
        return 3

    print("[EXTRACT] CSV gerado:", args.saida)

    return 0 if conjunto_valido else 1


if __name__ == "__main__":
    sys.exit(main())