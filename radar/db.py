"""Acesso ao banco SQLite. Esquema conforme SPEC §6 (+ campos auxiliares)."""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from .config import RAIZ

CONTRATACOES_COLUMNS = {
    "id_pncp", "orgao", "cnpj_orgao", "ano_compra", "sequencial", "uf",
    "municipio", "modalidade", "modalidade_id", "objeto", "valor_estimado",
    "data_publicacao", "data_abertura", "data_encerramento_propostas",
    "exclusivo_mei_epp", "propostas_abertas", "url_oficial",
    "url_sistema_origem", "status_validacao", "motivo_validacao",
    "raw_json", "coletado_em",
}
ALLOWED_TABLES = {
    "contratacoes", "anexos", "analises", "assinantes", "envios",
    "leads", "metricas_semana", "triagens",
}

DDL = """
CREATE TABLE IF NOT EXISTS contratacoes (
  id_pncp                    TEXT PRIMARY KEY,
  orgao                      TEXT,
  cnpj_orgao                 TEXT,
  ano_compra                 INTEGER,
  sequencial                 INTEGER,
  uf                         TEXT,
  municipio                  TEXT,
  modalidade                 TEXT,
  modalidade_id              INTEGER,
  objeto                     TEXT,
  valor_estimado             REAL,
  data_publicacao            TEXT,
  data_abertura              TEXT,
  data_encerramento_propostas TEXT,
  exclusivo_mei_epp          INTEGER,
  propostas_abertas          INTEGER,
  url_oficial                TEXT,
  url_sistema_origem         TEXT,
  status_validacao           TEXT,
  motivo_validacao           TEXT,
  raw_json                   TEXT,
  coletado_em                TEXT
);
CREATE INDEX IF NOT EXISTS ix_contratacoes_uf_prazo
  ON contratacoes (uf, data_encerramento_propostas);
CREATE INDEX IF NOT EXISTS ix_contratacoes_status ON contratacoes (status_validacao);

CREATE TABLE IF NOT EXISTS anexos (
  id                    INTEGER PRIMARY KEY AUTOINCREMENT,
  id_pncp               TEXT NOT NULL,
  nome                  TEXT,
  url                   TEXT,
  tipo_documento        TEXT,
  sequencial_documento  INTEGER,
  texto_extraido        TEXT,
  hash                  TEXT,
  baixado_em            TEXT,
  UNIQUE (id_pncp, sequencial_documento)
);

CREATE TABLE IF NOT EXISTS analises (
  id             INTEGER PRIMARY KEY AUTOINCREMENT,
  id_pncp        TEXT NOT NULL,
  nicho          TEXT,
  resumo         TEXT,
  checklist_json TEXT,
  risco          TEXT,
  motivo_risco   TEXT,
  verificado     INTEGER DEFAULT 0,
  modelo_usado   TEXT,
  tokens_gastos  INTEGER,
  criado_em      TEXT
);

CREATE TABLE IF NOT EXISTS assinantes (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  canal      TEXT,
  chat_id    TEXT,
  nichos     TEXT,
  ufs        TEXT,
  plano      TEXT,
  status     TEXT,
  origem     TEXT,
  criado_em  TEXT
);

CREATE TABLE IF NOT EXISTS envios (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  assinante_id  INTEGER,
  id_pncp       TEXT,
  enviado_em    TEXT,
  clicou        INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS leads (
  id                INTEGER PRIMARY KEY AUTOINCREMENT,
  cnpj              TEXT UNIQUE,
  razao_social      TEXT,
  municipio         TEXT,
  cnae              TEXT,
  porte             TEXT,
  telefone_publico  TEXT,
  email_publico     TEXT,
  origem_dado       TEXT,
  motivo_do_fit     TEXT,
  status            TEXT DEFAULT 'novo',
  optout            INTEGER DEFAULT 0,
  notas             TEXT,
  criado_em         TEXT
);

CREATE TABLE IF NOT EXISTS metricas_semana (
  semana            TEXT PRIMARY KEY,
  assinantes_novos  INTEGER,
  ativos            INTEGER,
  churn             INTEGER,
  receita           REAL,
  custo_ia          REAL,
  taxa_clique       REAL
);

CREATE TABLE IF NOT EXISTS triagens (
  id_pncp        TEXT PRIMARY KEY,
  nicho          TEXT,
  confianca      REAL,
  palavras_chave TEXT,
  modelo_usado   TEXT,
  criado_em      TEXT
);
"""


def caminho_padrao() -> Path:
    return Path(os.environ.get("RADAR_DB") or (RAIZ / "data" / "radar.db"))


def conectar(caminho: str | Path | None = None) -> sqlite3.Connection:
    p = Path(caminho) if caminho else caminho_padrao()
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p), timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    try:
        os.chmod(p, 0o600)
    except OSError:
        # Some platforms/filesystems do not support POSIX permission bits.
        pass
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(DDL)
    conn.commit()


def upsert_contratacao(conn: sqlite3.Connection, row: dict) -> bool:
    """Insere ou atualiza usando exclusivamente colunas conhecidas do schema."""
    if not isinstance(row, dict):
        raise TypeError("row deve ser um dicionário.")
    if not row.get("id_pncp") or not isinstance(row["id_pncp"], str):
        raise ValueError("id_pncp é obrigatório e deve ser texto.")
    invalid = set(row) - CONTRATACOES_COLUMNS
    if invalid:
        raise ValueError(f"Colunas não permitidas: {', '.join(sorted(map(str, invalid)))}")

    cols = list(row)
    cur = conn.execute(
        "SELECT 1 FROM contratacoes WHERE id_pncp = ?",
        (row["id_pncp"],),
    )
    novo = cur.fetchone() is None
    placeholders = ",".join("?" for _ in cols)
    if len(cols) == 1:
        conflict = "ON CONFLICT(id_pncp) DO NOTHING"
    else:
        atualiza = ",".join(
            f"{column}=excluded.{column}" for column in cols if column != "id_pncp"
        )
        conflict = f"ON CONFLICT(id_pncp) DO UPDATE SET {atualiza}"
    sql = (
        f"INSERT INTO contratacoes ({','.join(cols)}) VALUES ({placeholders}) "
        f"{conflict}"
    )
    conn.execute(sql, [row[column] for column in cols])
    conn.commit()
    return novo


def contar(conn: sqlite3.Connection, tabela: str = "contratacoes") -> int:
    """Conta registros somente em tabelas internas previamente autorizadas."""
    if tabela not in ALLOWED_TABLES:
        raise ValueError(f"Tabela não permitida: {tabela}")
    return conn.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0]
