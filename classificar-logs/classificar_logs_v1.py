import argparse
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
import pandas as pd


def norm_txt(val) -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return ""
    s = unicodedata.normalize("NFKD", str(val).strip().lower())
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", s)


def ler_tabela(caminho: Path) -> pd.DataFrame:
    if caminho.suffix.lower() == ".csv":
        return pd.read_csv(caminho, dtype=str, keep_default_na=False)
    return pd.read_excel(caminho, dtype=str, keep_default_na=False)


def salvar_tabela(df: pd.DataFrame, caminho: Path) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    if caminho.suffix.lower() == ".csv":
        df.to_csv(caminho, index=False, encoding="utf-8-sig")
    else:
        df.to_excel(caminho, index=False)


def resolver_coluna(df: pd.DataFrame, nome_alvo: str, aliases: dict) -> str:
    mapa = {norm_txt(c): c for c in df.columns}
    candidatos = [nome_alvo] + list(aliases.get(nome_alvo, []))
    for cand in candidatos:
        chave = norm_txt(cand)
        if chave in mapa:
            return mapa[chave]
    raise KeyError(f"Coluna não encontrada para '{nome_alvo}'.")


def casar_regra(texto_agrupado: str, regra: dict) -> bool:
    exclusoes = [norm_txt(x) for x in regra.get("exclusoes", []) if x]
    if any(re.search(rf"(?<!\w){re.escape(ex)}(?!\w)", texto_agrupado) for ex in exclusoes):
        return False

    for termo in regra.get("termos", []):
        t = norm_txt(termo)
        if not t:
            continue
        if regra.get("usar_regex", False):
            if re.search(termo, texto_agrupado, flags=re.IGNORECASE):
                return True
        elif re.search(rf"(?<!\w){re.escape(t)}(?!\w)", texto_agrupado):
            return True
    return False


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--logs-input", required=True)
    p.add_argument("--target-input", required=True)
    p.add_argument("--rules", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--report", default="relatorio_auditoria.json")
    args = p.parse_args()

    cfg = json.loads(Path(args.rules).read_text(encoding="utf-8"))
    aliases = cfg.get("aliases", {})
    col_cfg = cfg.get("colunas", {})
    regras = cfg.get("regras", [])
    padrao_sem_match = str(cfg.get("rotulo_sem_match", "sem informação")).strip() or "sem informação"
    preservar_existente = bool(cfg.get("preservar_existente", False))

    df_logs = ler_tabela(Path(args.logs_input))
    df_alvo = ler_tabela(Path(args.target_input))

    chave_logs = resolver_coluna(df_logs, col_cfg.get("chave_logs", "chave"), aliases)
    texto_log = resolver_coluna(df_logs, col_cfg.get("texto_log", "log"), aliases)

    chave_alvo = resolver_coluna(df_alvo, col_cfg.get("chave_alvo", "chave"), aliases)
    destino_col = col_cfg.get("destino_alvo", "motivo_padronizado")

    if destino_col not in df_alvo.columns:
        df_alvo[destino_col] = ""

    grupos = defaultdict(list)
    for _, row in df_logs.iterrows():
        k = str(row.get(chave_logs, "")).strip()
        if k:
            grupos[k].append(norm_txt(row.get(texto_log, "")))

    mapa_rotulos = {}
    chaves_com_match = set()
    for k, itens in grupos.items():
        bloco = " | ".join(x for x in itens if x)
        if not bloco:
            mapa_rotulos[k] = padrao_sem_match
            continue

        escolhido = padrao_sem_match
        for regra in regras:
            if casar_regra(bloco, regra):
                escolhido = regra["rotulo"]
                chaves_com_match.add(k)
                break
        mapa_rotulos[k] = escolhido

    sem_info_count = 0
    atualizadas_count = 0

    def aplicar_linha(row):
        nonlocal sem_info_count, atualizadas_count
        k = str(row.get(chave_alvo, "")).strip()
        atual = str(row.get(destino_col, "")).strip()

        if k in mapa_rotulos:
            candidato = mapa_rotulos[k]
            if candidato == padrao_sem_match and preservar_existente and atual:
                return atual
            if candidato == padrao_sem_match:
                sem_info_count += 1
            else:
                atualizadas_count += 1
            return candidato

        if preservar_existente and atual:
            return atual
        sem_info_count += 1
        return padrao_sem_match

    df_alvo[destino_col] = df_alvo.apply(aplicar_linha, axis=1)
    salvar_tabela(df_alvo, Path(args.output))

    chaves_alvo = {str(x).strip() for x in df_alvo[chave_alvo] if str(x).strip()}
    resumo = {
        "linhas_destino": len(df_alvo),
        "chaves_unicas_logs": len(grupos),
        "chaves_com_match_regra": len(chaves_com_match),
        "chaves_alvo_sem_log": sorted(chaves_alvo - set(grupos.keys()))[:50],
        "linhas_classificadas_regra": atualizadas_count,
        "linhas_sem_informacao": sem_info_count,
        "rotulo_sem_match": padrao_sem_match,
    }
    Path(args.report).write_text(json.dumps(resumo, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(resumo, ensure_ascii=False))


if __name__ == "__main__":
    main()