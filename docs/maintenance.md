# Manutenção e continuidade do projeto

Este documento apresenta orientações para a manutenção do sistema desenvolvido no projeto `hpc-performance-monitoring` e as etapas previstas para sua continuidade no *cluster* Tuco-Tuco.

## Manutenção do ambiente

A manutenção deve preservar as condições experimentais estabelecidas e a comparabilidade das medições de desempenho.

- Verificar a disponibilidade dos nós e eventuais alterações na configuração do Slurm antes de novas rodadas.
- Preservar os arquivos `spack.yaml` e `spack.lock` dos ambientes de software utilizados.
- Avaliar os impactos de atualizações dos *benchmarks*, das dependências e dos mecanismos de comunicação.
- Utilizar ambientes independentes para avaliar novas configurações de software.

Os procedimentos de reprodução e preservação dos ambientes estão descritos em [Ambiente de software](software-environment.md). Os problemas relacionados à infraestrutura devem ser encaminhados à administração do *cluster*.

## Manutenção dos scripts

Após alterações nos scripts de execução ou processamento, recomenda-se realizar uma rodada de teste na categoria `integration-tests`, verificando a execução dos *jobs*, a validade das medições e a geração dos resultados esperados.

As alterações devem ser registradas no Git e na documentação correspondente. Os procedimentos de execução e validação da automação estão descritos em [HPL — Automação das rodadas experimentais](hpl-automation.md).

## Preservação dos resultados

Os registros originais do *baseline* devem ser preservados. Novas rodadas experimentais devem utilizar diretórios independentes, mantendo a identificação das condições de execução e a rastreabilidade dos resultados.

Alterações relevantes nas condições experimentais devem ser avaliadas antes da comparação com as medições anteriores, podendo exigir o estabelecimento de uma nova referência de desempenho.

A organização e o versionamento dos registros estão descritos em [Organização dos dados e resultados experimentais](data-organization.md). Para dificuldades de execução e processamento, consulte [Diagnóstico e resolução de problemas](troubleshooting.md).

## Continuidade do projeto

A implementação atual permite a realização de rodadas automatizadas do HPL sob demanda. Os testes do OSU permanecem em caráter preliminar.

As seguintes etapas correspondem às atividades ainda pendentes do planejamento original:

| Etapa | Atividades previstas |
| --- | --- |
| Validação do HPL com quatro nós | Validar a configuração preparada e realizar as medições de referência após o restabelecimento do nó `n001` |
| Consolidação dos experimentos do OSU | Avaliar diferentes combinações de nós, realizar repetições, estabelecer uma referência de latência e largura de banda e automatizar a execução e o processamento dos resultados |
| Execução periódica | Implementar e validar uma rotina semanal de execução dos *benchmarks*, sem intervenção manual |
| Consolidação do histórico | Integrar os resultados das rodadas e gerar gráficos da evolução temporal do desempenho computacional e da comunicação MPI |
| Comparação de desempenho | Comparar as medições com o *baseline* e com rodadas anteriores, identificando tendências e possíveis regressões |
| Diagnóstico de variações | Confirmar alterações por meio de novas medições, verificar as condições experimentais e documentar as investigações |
| Geração de relatórios | Automatizar a apresentação das estatísticas, dos gráficos e das comparações de desempenho, utilizando o diretório `reports/` |

O monitoramento periódico e a análise histórica constituem as etapas necessárias para a consolidação do sistema de monitoramento de desempenho.
