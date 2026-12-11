from pathlib import Path
import argparse
import csv
import math
import sys
from datetime import datetime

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

# Novas colunas: preservam todas as colunas anteriores.
colunas += ["medicao_valida", "diagnostico_medicao", "baseline_valido"]

# Condicoes experimentais de referencia da Semana 7.
configuracao_esperada = {
    "N": 32768, "NB": 128, "P": 4,
    "processos_por_no": 16, "threads_openmp": 1,
    "threads_openblas": 1, "PMAP": "Column-major process mapping",
    "limite_residuo": 16.0
}

# Todos os campos extraidos do .out sao obrigatorios neste baseline.
campos_obrigatorios = list(campos.values()) + [
    "repeticao", "versao_mpi", "versao_hpl", "checksum_spack",
    "checksum_hpl", "N", "NB", "P", "Q", "tempo_s", "gflops",
    "variante", "limite_residuo", "residuo", "resultado"
] + parametros
for op in operacoes:
    campos_obrigatorios.append("tempo_" + op.replace(" ", "_") + "_s")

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

    saida_baseline = Path(
        raiz_projeto / "data/processed/hpl/baseline/measurements.csv"
    )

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

def validar_err(arquivo_err, dados):
    # Por padrão, não consideramos um arquivo ausente como validado.
    dados["binding_valido"] = "NAO_VERIFICADO"
    dados["stderr_sem_mensagens"] = "NAO_VERIFICADO"
    if not arquivo_err.is_file():
        dados["diagnostico_binding"] = "Arquivo .err ausente"
        return

    dados["arquivo_err"] = arquivo_err.name
    ranks = []
    cores = []
    processos_por_no = {}
    mensagens = []
    problemas = []
    quantidade_binding = 0

    with open(arquivo_err, "r", encoding="utf-8") as arquivo:
        for linha in arquivo:
            linha = linha.strip()
            if not linha:
                continue

            # Qualquer mensagem diferente de um registro de binding
            # precisa ser examinada (pode ser erro, aviso ou informação).
            if "MCW rank " not in linha or " bound to " not in linha:
                mensagens.append(linha)
                continue

            quantidade_binding += 1
            # Exemplo: [n002:10425] MCW rank 0 bound to socket 0[core 0[hwt 0-1]]: ...
            # A descrição da afinidade está antes de ": ".
            descricao = linha.split(": ", 1)[0]
            if (descricao.count("socket ") != 1 or
                    descricao.count("[core ") != 1):
                problemas.append("Binding não corresponde a um único core: " + linha)
                continue

            try:
                no = linha.split(":", 1)[0].lstrip("[")
                rank = int(descricao.split("MCW rank ", 1)[1].split()[0])
                socket = int(descricao.split("socket ", 1)[1].split("[", 1)[0])
                core = int(descricao.split("[core ", 1)[1].split("[", 1)[0])
            except (ValueError, IndexError):
                problemas.append("Formato de binding não reconhecido: " + linha)
                continue

            # O mesmo número de core em nós diferentes não é um conflito.
            identificador_core = (no, socket, core)
            if rank in ranks:
                problemas.append("Rank repetido: " + str(rank))
            if identificador_core in cores:
                problemas.append("Core compartilhado: " + str(identificador_core))

            ranks.append(rank)
            cores.append(identificador_core)
            if no not in processos_por_no:
                processos_por_no[no] = 0
            processos_por_no[no] += 1

    # Confere o binding com os recursos registrados no .out.
    try:
        total_esperado = int(dados["processos_mpi"])
        nos_esperados = int(dados["quantidade_nos"])
        por_no_esperado = int(dados["processos_por_no"])
        if total_esperado <= 0 or nos_esperados <= 0 or por_no_esperado <= 0:
            raise ValueError("Recursos inválidos")
        if sorted(ranks) != list(range(total_esperado)):
            problemas.append("Ranks diferentes dos esperados")
        if quantidade_binding != total_esperado:
            problemas.append("Quantidade de registros de binding incorreta")
        if len(processos_por_no) != nos_esperados:
            problemas.append("Quantidade de nós incorreta")
        for no in processos_por_no:
            if processos_por_no[no] != por_no_esperado:
                problemas.append("Quantidade de processos incorreta em " + no)
    except (KeyError, ValueError):
        problemas.append("Recursos esperados ausentes ou inválidos no .out")

    dados["registros_binding"] = quantidade_binding
    dados["outras_linhas_stderr"] = len(mensagens)
    dados["mensagens_stderr"] = " | ".join(mensagens)
    dados["stderr_sem_mensagens"] = "SIM" if not mensagens else "NAO"
    dados["binding_valido"] = "SIM" if not problemas else "NAO"
    dados["diagnostico_binding"] = " | ".join(problemas)


def registrar(dados, problemas, coluna, valor):
    # Nao sobrescreve silenciosamente um campo que aparece duas vezes.
    if coluna in dados:
        problemas.append("Campo duplicado: " + coluna)
    else:
        dados[coluna] = valor


def extrair_resultado(arquivo_out, problemas):
    dados = {}
    dados["arquivo_out"] = arquivo_out.name

    try:
        with open(arquivo_out, "r", encoding="utf-8") as arquivo:
            linhas = arquivo.readlines()
    except (OSError, UnicodeError) as erro:
        problemas.append("Falha na leitura do .out: " + str(erro))
        linhas = []

    lendo_parametros = False

    for i, linha in enumerate(linhas):
        linha = linha.strip()

        # Cabeçalho: campos no formato "chave: valor".
        if ":" in linha:
            chave, valor = linha.split(":", 1)
            chave = chave.strip()
            valor = valor.strip()

            if chave in campos:
                registrar(dados, problemas, campos[chave], valor)

            if lendo_parametros and chave in parametros:
                registrar(dados, problemas, chave, valor)

        # Delimita a seção de parâmetros efetivamente utilizados.
        if linha.startswith("The following parameter values will be used:"):
            lendo_parametros = True
        elif lendo_parametros and linha.startswith("---"):
            lendo_parametros = False

        # Versões do software.
        if linha.startswith("mpirun (Open MPI)"):
            registrar(dados, problemas, "versao_mpi", linha.split()[-1])

        if linha.startswith("HPLinpack ") and "--" in linha:
            registrar(dados, problemas, "versao_hpl", linha.split()[1])

        # Os checksums estão na linha seguinte ao rótulo.
        if linha == "Checksum do ambiente Spack:" and i + 1 < len(linhas):
            partes = linhas[i + 1].split()
            if partes:
                registrar(dados, problemas, "checksum_spack", partes[0])

        if linha == "Checksum da configuracao HPL:" and i + 1 < len(linhas):
            partes = linhas[i + 1].split()
            if partes:
                registrar(dados, problemas, "checksum_hpl", partes[0])

        # Linha final de desempenho (não as linhas de progresso).
        partes = linha.split()

        if len(partes) == 7 and linha.startswith(("WC", "WR")):
            registrar(dados, problemas, "variante", partes[0])
            registrar(dados, problemas, "N", partes[1])
            registrar(dados, problemas, "NB", partes[2])
            registrar(dados, problemas, "P", partes[3])
            registrar(dados, problemas, "Q", partes[4])
            registrar(dados, problemas, "tempo_s", partes[5])
            registrar(dados, problemas, "gflops", partes[6])

        # Tempos internos.
        for op in operacoes:
            if "Max aggregated wall time " + op + " " in linha:
                coluna = "tempo_" + op.replace(" ", "_") + "_s"
                registrar(dados, problemas, coluna, linha.split(":")[-1].strip())

        # Limite usado na validação numérica.
        if linha.startswith("- Computational tests pass if scaled residuals"):
            registrar(dados, problemas, "limite_residuo", linha.split()[-1])

        # Resíduo numérico e resultado.
        if linha.startswith("||Ax-b||") and "=" in linha:
            partes = linha.split("=", 1)[1].split()
            if partes:
                registrar(dados, problemas, "residuo", partes[0])
                registrar(dados, problemas, "resultado", partes[-1])
            else:
                problemas.append("Linha de residuo incompleta")

    # Identifica a repetição pelo último trecho do nome do job.
    nome_job = dados.get("nome_job", "")
    repeticao = nome_job.split("-")[-1]

    if repeticao.startswith("r") and repeticao[1:].isdigit():
        dados["repeticao"] = int(repeticao[1:])

    # Valida o .err correspondente ao arquivo .out.
    arquivo_err = arquivo_out.with_suffix(".err")
    try:
        validar_err(arquivo_err, dados)
    except (OSError, UnicodeError) as erro:
        dados["binding_valido"] = "NAO_VERIFICADO"
        dados["stderr_sem_mensagens"] = "NAO_VERIFICADO"
        dados["diagnostico_binding"] = "Falha na leitura do .err: " + str(erro)

    return dados


def validar_medicao(dados, problemas, quantidades_nos, repeticoes_esperadas):
    # 1. Verifica se os campos obrigatorios estao presentes.
    for coluna in campos_obrigatorios:
        if coluna not in dados or dados[coluna] == "":
            problemas.append("Campo ausente: " + coluna)

    # Converte os numeros somente depois da extracao. Assim, um valor
    # incorreto nao interrompe o processamento dos outros arquivos.
    inteiros = ["job_id", "repeticao", "quantidade_nos", "processos_mpi",
                "processos_por_no", "threads_openmp", "threads_openblas",
                "N", "NB", "P", "Q"]
    reais_positivos = ["tempo_s", "gflops", "limite_residuo"]
    reais_nao_negativos = ["residuo"]
    for op in operacoes:
        reais_nao_negativos.append("tempo_" + op.replace(" ", "_") + "_s")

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
        except (ValueError, OverflowError):
            problemas.append("Valor numerico invalido: " + coluna)

    # Datas em UTC e ordem cronologica da execucao.
    try:
        inicio = datetime.strptime(dados["data_inicial"], "%Y-%m-%dT%H:%M:%SZ")
        fim = datetime.strptime(dados["data_final"], "%Y-%m-%dT%H:%M:%SZ")
        if fim < inicio:
            problemas.append("Data final anterior a data inicial")
    except (KeyError, ValueError):
        problemas.append("Datas ausentes ou invalidas")

    # Verifica o formato SHA-256 (nao recalcula o hash dos arquivos).
    for coluna in ["checksum_spack", "checksum_hpl"]:
        valor = dados.get(coluna, "")
        if len(valor) != 64 or any(c not in "0123456789abcdefABCDEF" for c in valor):
            problemas.append("Checksum invalido: " + coluna)

    # 2. Consistencia entre nome do arquivo, recursos e grade MPI.
    try:
        job_arquivo = int(Path(dados["arquivo_out"]).stem.split("-")[-1])
        if int(dados["job_id"]) != job_arquivo:
            problemas.append("JobID diferente do nome do arquivo")
        nos = int(dados["quantidade_nos"])
        mpi = int(dados["processos_mpi"])
        por_no = int(dados["processos_por_no"])
        if mpi != nos * por_no:
            problemas.append("MPI diferente de nos x processos por no")
        if int(dados["P"]) * int(dados["Q"]) != mpi:
            problemas.append("P x Q diferente da quantidade de processos MPI")
        if int(dados["Q"]) != 4 * nos:
            problemas.append("Q diferente do esperado para a configuração")
    except (KeyError, ValueError, OverflowError):
        problemas.append("Nao foi possivel verificar a consistencia dos recursos")

    # Configuracao experimental previamente definida para a Semana 7.
    for coluna, esperado in configuracao_esperada.items():
        if dados.get(coluna) != esperado:
            problemas.append("Configuracao diferente da esperada: " + coluna)

    if dados.get("quantidade_nos") not in quantidades_nos:
        problemas.append("Quantidade de nos fora do conjunto esperado")
    if dados.get("repeticao") not in repeticoes_esperadas:
        problemas.append("Repeticao fora do conjunto esperado")

    # O resultado do HPL, o residuo e o .err precisam estar corretos.
    if dados.get("resultado") != "PASSED":
        problemas.append("Validacao numerica do HPL nao aprovada")
    try:
        residuo = float(dados["residuo"])
        limite = float(dados["limite_residuo"])
        if not (0 <= residuo < limite):
            problemas.append("Residuo fora do limite")
    except (KeyError, ValueError):
        problemas.append("Nao foi possivel verificar o residuo")
    if dados.get("binding_valido") != "SIM":
        problemas.append("Binding nao aprovado; confira diagnostico_binding")
    if dados.get("stderr_sem_mensagens") != "SIM":
        problemas.append("Confira o arquivo .err")


def verificar_consistencia(resultados, problemas_por_medicao, campos_comparacao):
    # Compara campos que devem permanecer constantes em um grupo.
    # Se houver divergencia, nao escolhe arbitrariamente uma referencia.
    for coluna in campos_comparacao:
        valores = []
        for dados in resultados:
            valor = dados.get(coluna)
            if valor is not None and valor != "" and valor not in valores:
                valores.append(valor)
        if len(valores) > 1:
            for dados in resultados:
                problemas_por_medicao[dados["arquivo_out"]].append(
                    "Configuracao divergente entre execucoes: " + coluna
                )

def validar_conjunto(resultados, problemas_por_medicao,
                     quantidades_nos, repeticoes_esperadas):

    # Verifica as repeticoes esperadas de cada quantidade de nos.
    problemas_conjunto = []

    for nos in quantidades_nos:
        grupo = []

        for dados in resultados:
            if dados.get("quantidade_nos") == nos:
                grupo.append(dados)

        for repeticao in repeticoes_esperadas:
            encontrados = []

            for dados in grupo:
                if dados.get("repeticao") == repeticao:
                    encontrados.append(dados)

            if len(encontrados) == 0:
                problemas_conjunto.append(
                    "Falta: {} no(s), repeticao {}".format(nos, repeticao)
                )

            elif len(encontrados) > 1:
                problemas_conjunto.append(
                    "Duplicada: {} no(s), repeticao {}".format(nos, repeticao)
                )

                for dados in encontrados:
                    problemas_por_medicao[dados["arquivo_out"]].append(
                        "Repeticao duplicada"
                    )

        # O checksum do HPL deve ser igual dentro do mesmo grupo.
        verificar_consistencia(
            grupo, problemas_por_medicao, ["checksum_hpl"]
        )

    # Parametros constantes nos experimentos de escalabilidade forte.
    campos_constantes = [
        "PFACT", "NBMIN", "NDIV", "RFACT", "BCAST", "DEPTH", "SWAP",
        "L1", "U", "EQUIL", "ALIGN", "checksum_spack", "versao_mpi",
        "versao_hpl", "variante", "btl_tcp_include", "btl_tcp_exclude",
        "oob_tcp_include"
    ]

    verificar_consistencia(
        resultados, problemas_por_medicao, campos_constantes
    )

    if len(resultados) != len(quantidades_nos) * len(repeticoes_esperadas):
        problemas_conjunto.append(
            "Quantidade total de medicoes diferente da esperada"
        )

    # Consolida os diagnosticos individuais sem descartar registros.
    validas = 0

    for dados in resultados:
        problemas = problemas_por_medicao[dados["arquivo_out"]]

        dados["medicao_valida"] = "SIM" if not problemas else "NAO"
        dados["diagnostico_medicao"] = " | ".join(problemas)

        if dados["medicao_valida"] == "SIM":
            validas += 1
        else:
            print("ATENCAO:", dados["arquivo_out"],
                  dados["diagnostico_medicao"])

            if dados.get("diagnostico_binding"):
                print("  Binding:", dados["diagnostico_binding"])

    if validas != len(resultados):
        problemas_conjunto.append("Existem medicoes invalidas")

    conjunto_valido = not problemas_conjunto

    # Preserva o nome da coluna para manter a compatibilidade.
    for dados in resultados:
        dados["baseline_valido"] = "SIM" if conjunto_valido else "NAO"

    for problema in problemas_conjunto:
        print("ATENCAO - conjunto:", problema)

    print("Medicoes validas:", validas, "/", len(resultados))
    print("Conjunto valido:", "SIM" if conjunto_valido else "NAO")

    return conjunto_valido


def main():
    args = ler_argumentos()

    quantidades_nos = args.nos
    repeticoes_esperadas = list(range(1, args.repeticoes + 1))

    # Localiza os arquivos .out em ordem de nome.
    arquivos = sorted(args.entrada.glob("hpl-*.out"))

    print("Diretorio de entrada:", args.entrada)
    print("Configuracoes de nos:", quantidades_nos)
    print("Repeticoes por configuracao:", args.repeticoes)
    print("Medicoes esperadas:", len(quantidades_nos) * args.repeticoes)

    resultados = []
    problemas_por_medicao = {}

    # Extrai e valida cada medicao individualmente.
    for arquivo_out in arquivos:
        problemas = []

        dados = extrair_resultado(arquivo_out, problemas)

        validar_medicao(
            dados, problemas, quantidades_nos, repeticoes_esperadas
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
            escritor = csv.DictWriter(arquivo, fieldnames=colunas)
            escritor.writeheader()
            escritor.writerows(resultados)

    except OSError as erro:
        print("Erro ao gravar CSV:", erro, file=sys.stderr)
        return 2

    print("Total de execucoes:", len(resultados))
    print("CSV gerado:", args.saida)

    return 0 if conjunto_valido else 1


if __name__ == "__main__":
    sys.exit(main())
