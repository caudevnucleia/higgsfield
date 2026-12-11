# Arquitetura do Higgsfield

Fork de [higgsfield-ai/higgsfield](https://github.com/higgsfield-ai/higgsfield), sob licença Apache-2.0. Este mapa foi produzido a partir da revisão estática do snapshot fornecido para análise.

| Etapa | Código | Papel |
| --- | --- | --- |
| Entrada | higgsfield/internal/main.py | Registra os comandos da CLI com Click. |
| Inicialização | higgsfield/internal/init.py | Copia o projeto de exemplo, renderiza a configuração e gera chaves de deploy. |
| Experimentos | higgsfield/internal/experiment/decorator.py | Registra a função de treinamento e os parâmetros declarados por decoradores. |
| GitHub Actions | higgsfield/internal/experiment/ast_parser.py e builder.py | Leem as declarações pelo AST e renderizam os templates Jinja. |
| Execução | higgsfield/internal/cli.py e launch.py | Inicializam o backend NCCL, localizam o experimento, convertem os parâmetros e chamam a função de treino. |
| Modelos e checkpoints | higgsfield/llama, higgsfield/mistral e higgsfield/checkpoint | Contêm integrações de modelos e utilitários de checkpoints distribuídos. |

O projeto inicializado contém src/config.py, um Dockerfile e exemplos de treino. Os workflows são gerados a partir de higgsfield/static/templates. A execução distribuída depende de Linux, GPUs NVIDIA, PyTorch/NCCL e da infraestrutura remota usada pelo projeto.

A verificação de sintaxe passou nos 41 arquivos Python do snapshot. A instalação do pacote, a execução em GPUs e os workflows remotos ainda precisam de validação.
