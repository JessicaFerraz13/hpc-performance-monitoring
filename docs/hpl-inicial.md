# HPL — Instalação e validação inicial

## Objetivo

Instalar, configurar e validar a execução do benchmark High Performance Linpack (HPL) no cluster Tuco-Tuco.

## Ambiente de software

- HPL: 2.3
- GCC: 12.1.0
- Open MPI: 4.1.8
- OpenBLAS: 0.3.34
- Gerenciador de pacotes: Spack
- Ambiente: benchmarks/spack-env
- Modelo de paralelismo: MPI puro
- OpenMP: desabilitado
- Multithreading da BLAS: desabilitado

## Metodologia de execução

A execução é realizada exclusivamente em nós de cálculo reservados pelo Slurm. Considerando a configuração simplificada de CPUs registradas no escalonador, utiliza-se a opção `--overcommit`.

Os processos MPI são distribuídos e associados individualmente aos núcleos físicos, utilizando `--map-by core` e `--bind-to core`. A sobressubscrição de slots no Open MPI é desabilitada.

A metodologia foi validada funcionalmente com 16 processos MPI em um único nó.

## Configuração do HPL

| Parâmetro | Valor |
|---|---|
| N | 8192 |
| NB | 128 |
| P | 4 |
| Q | 4 |
| PMAP | Row-major |
| Threshold | 16.0 |
| PFACT | Crout |
| NBMIN | 4 |
| NDIV | 2 |
| RFACT | Right-looking |
| BCAST | Modified One-Ring |
| DEPTH | 0 |
| SWAP | Misto |
| Swapping threshold | 128 |
| L1 | Transposto |
| U | Transposto |
| Equilibration | Habilitado |
| Alignment | 8 doubles |

## Primeiro resultado válido

| Informação | Resultado |
|---|---|
| Data e hora UTC | 2026-12-02 00:59:19 |
| JobID | 1085 |
| Nó | n002 |
| Número de nós | 1 |
| Processos MPI | 16 |
| Núcleos físicos utilizados | 16 |
| Tempo de resolução | 1,10 s |
| Desempenho | 332,14 GFLOPS |
| Resíduo normalizado | 2.23350767e-03 |
| Validação numérica | PASSED |

## Arquivos relacionados

- benchmarks/hpl/configs/preliminary/HPL.dat
- scripts/run-hpl-preliminary.sh
- data/raw/hpl/preliminary/hpl-1085.out
- data/raw/hpl/preliminary/hpl-1085.err

## Conclusão

O benchmark HPL foi instalado, configurado e executado com sucesso em um nó de cálculo. A distribuição dos processos MPI pelos 16 núcleos físicos foi confirmada, e o resultado passou na validação numérica.

O experimento possui caráter de validação funcional e não representa um baseline definitivo de desempenho.

Uma execução preliminar realizada diretamente no front-end foi excluída dos resultados experimentais.

## Limitações e trabalhos futuros

- Confirmar com a administração a política de utilização integral dos nós reservados.
- Validar a execução com múltiplos nós.
- Investigar o transporte de comunicação InfiniBand.
- Avaliar tamanhos maiores de problema.
- Realizar repetições e estabelecer o baseline de desempenho.
