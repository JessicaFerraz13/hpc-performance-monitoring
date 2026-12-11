from pathlib import Path
import csv

# Caminhos relativos à raiz do projeto.
pasta_entrada = Path("data/raw/hpl/baseline")
arquivo_saida = Path("data/processed/hpl/baseline_measurements.csv")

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


def extrair_resultado(arquivo_out):
    dados = {}
    dados["arquivo_out"] = arquivo_out.name

    with open(arquivo_out, "r", encoding="utf-8") as arquivo:
        linhas = arquivo.readlines()

    lendo_parametros = False

    for i, linha in enumerate(linhas):
        linha = linha.strip()

        # Cabeçalho: campos no formato "chave: valor".
        if ":" in linha:
            chave, valor = linha.split(":", 1)
            chave = chave.strip()
            valor = valor.strip()

            if chave in campos:
                dados[campos[chave]] = valor

            if lendo_parametros and chave in parametros:
                dados[chave] = valor

        # Delimita a seção de parâmetros efetivamente utilizados.
        if linha.startswith("The following parameter values will be used:"):
            lendo_parametros = True
        elif lendo_parametros and linha.startswith("---"):
            lendo_parametros = False

        # Versões do software.
        if linha.startswith("mpirun (Open MPI)"):
            dados["versao_mpi"] = linha.split()[-1]

        if linha.startswith("HPLinpack ") and "--" in linha:
            dados["versao_hpl"] = linha.split()[1]

        # Os checksums estão na linha seguinte ao rótulo.
        if linha == "Checksum do ambiente Spack:" and i + 1 < len(linhas):
            partes = linhas[i + 1].split()
            if partes:
                dados["checksum_spack"] = partes[0]

        if linha == "Checksum da configuracao HPL:" and i + 1 < len(linhas):
            partes = linhas[i + 1].split()
            if partes:
                dados["checksum_hpl"] = partes[0]

        # Linha final de desempenho (não as linhas de progresso).
        partes = linha.split()

        if len(partes) == 7 and linha.startswith(("WC", "WR")):
            dados["variante"] = partes[0]
            dados["N"] = int(partes[1])
            dados["NB"] = int(partes[2])
            dados["P"] = int(partes[3])
            dados["Q"] = int(partes[4])
            dados["tempo_s"] = float(partes[5])
            dados["gflops"] = float(partes[6])

        # Tempos internos.
        for op in operacoes:
            if "Max aggregated wall time " + op + " " in linha:
                coluna = "tempo_" + op.replace(" ", "_") + "_s"
                dados[coluna] = float(linha.split(":")[-1].strip())

        # Limite usado na validação numérica.
        if linha.startswith("- Computational tests pass if scaled residuals"):
            dados["limite_residuo"] = float(linha.split()[-1])

        # Resíduo numérico e resultado.
        if linha.startswith("||Ax-b||") and "=" in linha:
            partes = linha.split("=", 1)[1].split()
            dados["residuo"] = float(partes[0])
            dados["resultado"] = partes[-1]

    # Identifica a repetição pelo último trecho do nome do job.
    nome_job = dados.get("nome_job", "")
    repeticao = nome_job.split("-")[-1]

    if repeticao.startswith("r") and repeticao[1:].isdigit():
        dados["repeticao"] = int(repeticao[1:])

    # Valida o .err correspondente ao arquivo .out.
    arquivo_err = arquivo_out.with_suffix(".err")
    validar_err(arquivo_err, dados)

    return dados


# Localiza e processa os arquivos .out em ordem de nome.
arquivos = sorted(pasta_entrada.glob("hpl-*.out"))

if not arquivos:
    raise SystemExit("Nenhum arquivo .out encontrado em " + str(pasta_entrada))

resultados = []

for arquivo_out in arquivos:
    dados = extrair_resultado(arquivo_out)
    resultados.append(dados)

    if dados.get("resultado") != "PASSED" or "gflops" not in dados:
        print("ATENCAO: confira", arquivo_out.name)

    if dados["binding_valido"] != "SIM":
        print("ATENCAO: binding não validado em", arquivo_out.name)
        print(dados["diagnostico_binding"])

    if dados["stderr_sem_mensagens"] != "SIM":
        print("ATENCAO: confira o .err de", arquivo_out.name)

# Cria o diretório de saída, caso ainda não exista.
arquivo_saida.parent.mkdir(parents=True, exist_ok=True)

# Gera o CSV com uma linha por execução.
with open(arquivo_saida, "w", encoding="utf-8", newline="") as arquivo:
    escritor = csv.DictWriter(arquivo, fieldnames=colunas)
    escritor.writeheader()
    escritor.writerows(resultados)

print("Total de execucoes:", len(resultados))
print("CSV gerado:", arquivo_saida)
