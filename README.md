# Agent-bots

# Instruções para a criação de um agente/automação
---
# Objetivo: Classificador Local Zero-LLM / Zero-API

Construir e validar um pipeline em Python que lê logs de assistência agrupados por chave (ex.: 3785950) e preenche uma coluna padronizada em outra planilha, **sem chamar LLM ou API externa em tempo de execução**.

## Estado atual
- `classificar_logs.py`: motor determinístico por chave, aliases, exclusões e regex.
- `regras.exemplo.json`: contrato neutro (os dados reais ficam apenas em `regras.local.json`, fora do Git).

## Tarefas para concluir
1. Revisar `regras.local.json` (nomes reais de colunas, prioridades e exclusões de siglas curtas).
2. Rodar testes em cópia sintética/anonimizada e gerar um `relatorio_auditoria.json` (chaves atualizadas, sem match, conflitos).
3. Opcional (zero custo): treinar um fallback offline `TfidfVectorizer` + `LinearSVC` salvo em `modelo_local.joblib` apenas para linhas sem match de regra, mantendo `fallback_llm: false`.
4. Empacotar execução em um `.bat`/`.ps1` local (sem depender de extensão de chat).


**zero LLM, zero API, agrupamento por chave na planilha de logs, atualização na planilha de destino sem perder linhas e "sem informação" como padrão quando nenhuma regra casar**


****zero LLM, zero API, agrupamento por chave na planilha de logs, atualização na planilha de destino sem perder linhas e "sem informação" como padrão quando nenhuma regra casar****
