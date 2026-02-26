"""
Contract document parser — supports .xlsx and .docx input formats.

.xlsx  Structured format exported from a legal tool:
         Sheet1 columns: index | object_id | type | clause_id | text
         type values: document_title | article | clause

.docx  Free-text Word document; structure is detected from paragraph
         content using Italian legal document conventions:
           - Title: first short paragraph (all-caps or title-like)
           - Articles: paragraphs matching "Articolo N." / "Art. N."
           - Clauses: paragraphs matching "N.M. text"
           - Everything else: preamble / unnumbered prose

Both formats produce the same ContractDocument object whose to_text()
method returns clean structured text ready to be passed to Claude.
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from pathlib import Path

import openpyxl
from docx import Document as DocxDocument

# ---------------------------------------------------------------------------
# Shared data model
# ---------------------------------------------------------------------------

@dataclass
class Clause:
    clause_id: str          # sub-number within article, e.g. "1", "2" (no dots)
    text: str               # clause body text


@dataclass
class Article:
    article_id: str         # article number, e.g. "1", "2"; "" for preamble
    title: str              # article heading / title
    clauses: list[Clause] = field(default_factory=list)


@dataclass
class ContractDocument:
    title: str
    articles: list[Article] = field(default_factory=list)
    source_format: str = ""     # "xlsx" or "docx"
    raw_rows: list[dict] = field(default_factory=list)   # kept for xlsx

    # ------------------------------------------------------------------
    def to_text(self) -> str:
        """
        Render the contract as clean structured plain text for Claude.

        Output example:
            # CONTRATTO DI SUBAPPALTO

            ## Articolo 1 – PREMESSE E ALLEGATI
              1.1. Le premesse e gli allegati...
              1.2. Il presente Contratto...

            ## Articolo 2 – OGGETTO
              2.1. L'Appaltatore affida...
        """
        parts: list[str] = []

        if self.title:
            parts.append(f"# {self.title}")

        for art in self.articles:
            art_id = art.article_id.strip(".")

            if art_id and art_id != "0":
                header = f"\n## Articolo {art_id}"
                if art.title:
                    header += f" – {art.title}"
            else:
                header = f"\n## {art.title}"
            parts.append(header)

            for clause in art.clauses:
                c_id = clause.clause_id.strip(".")
                if c_id and art_id and art_id != "0":
                    parts.append(f"  {art_id}.{c_id}. {clause.text}")
                elif c_id:
                    parts.append(f"  {c_id}. {clause.text}")
                else:
                    parts.append(f"  {clause.text}")

        return "\n".join(parts)

    def clause_count(self) -> int:
        return sum(len(a.clauses) for a in self.articles)


# ---------------------------------------------------------------------------
# Supported formats
# ---------------------------------------------------------------------------

SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({".xlsx", ".docx"})


def supported_extension(filename: str) -> str | None:
    """Return the lowercase extension if supported, else None."""
    ext = Path(filename).suffix.lower()
    return ext if ext in SUPPORTED_EXTENSIONS else None


# ---------------------------------------------------------------------------
# Unified entry points
# ---------------------------------------------------------------------------

def validate_contract_file(file_bytes: bytes, filename: str) -> bool:
    """Return True if file_bytes is a valid file of the expected type."""
    ext = Path(filename).suffix.lower()
    try:
        if ext == ".xlsx":
            openpyxl.load_workbook(io.BytesIO(file_bytes), read_only=True)
        elif ext == ".docx":
            DocxDocument(io.BytesIO(file_bytes))
        else:
            return False
        return True
    except Exception:
        return False


def parse_contract(file_bytes: bytes, filename: str) -> ContractDocument:
    """
    Parse a contract from bytes, routing to the correct parser based on
    the file extension in *filename*.

    Raises:
        ValueError  – unsupported extension or structural problem in file.
    """
    ext = Path(filename).suffix.lower()
    if ext == ".xlsx":
        return parse_contract_xlsx(file_bytes)
    elif ext == ".docx":
        return parse_contract_docx(file_bytes)
    else:
        raise ValueError(
            f"Formato '{ext}' non supportato. "
            f"Formati accettati: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )


# ---------------------------------------------------------------------------
# .xlsx parser
# ---------------------------------------------------------------------------

_SHEET_NAME  = "Sheet1"
_COL_TYPE     = 2
_COL_CLAUSE_ID = 3
_COL_TEXT     = 4

_TYPE_TITLE   = "document_title"
_TYPE_ARTICLE = "article"
_TYPE_CLAUSE  = "clause"


def parse_contract_xlsx(file_bytes: bytes) -> ContractDocument:
    """Parse a structured Excel contract (Sheet1 with type/clause_id/text columns)."""
    wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)

    if _SHEET_NAME not in wb.sheetnames:
        raise ValueError(
            f"Foglio '{_SHEET_NAME}' non trovato. "
            f"Fogli disponibili: {', '.join(wb.sheetnames)}"
        )

    ws = wb[_SHEET_NAME]
    rows = list(ws.iter_rows(min_row=2, values_only=True))

    if not rows:
        raise ValueError(f"Il foglio '{_SHEET_NAME}' è vuoto.")

    doc = ContractDocument(title="", source_format="xlsx")
    current_article: Article | None = None

    for raw_row in rows:
        row = list(raw_row) + [None] * max(0, 5 - len(raw_row))

        row_type  = str(row[_COL_TYPE]).strip()      if row[_COL_TYPE]  is not None else ""
        clause_id = str(row[_COL_CLAUSE_ID]).strip() if row[_COL_CLAUSE_ID] is not None else ""
        text      = str(row[_COL_TEXT]).strip()      if row[_COL_TEXT]  is not None else ""

        if not row_type or not text:
            continue

        doc.raw_rows.append({"type": row_type, "clause_id": clause_id, "text": text})

        if row_type == _TYPE_TITLE:
            doc.title = text

        elif row_type == _TYPE_ARTICLE:
            current_article = Article(
                article_id=clause_id.rstrip("."),
                title=text,
            )
            doc.articles.append(current_article)

        elif row_type == _TYPE_CLAUSE:
            if current_article is None:
                current_article = Article(article_id="", title="Clausole generali")
                doc.articles.append(current_article)
            current_article.clauses.append(
                Clause(clause_id=clause_id.rstrip("."), text=text)
            )

    if not doc.title and not doc.articles:
        raise ValueError(
            "Nessun contenuto riconoscibile. "
            f"La colonna 'type' deve contenere '{_TYPE_TITLE}', "
            f"'{_TYPE_ARTICLE}' o '{_TYPE_CLAUSE}'."
        )

    return doc


# ---------------------------------------------------------------------------
# .docx parser
# ---------------------------------------------------------------------------

# "Articolo 1" / "Articolo 1." / "Art. 1" / "ART. 2 – Titolo"
_ART_RE = re.compile(
    r"^(?:Articolo|ARTICOLO|Art\.?)\s+(\d+)\.?\s*[–\-:]?\s*(.*)$",
    re.IGNORECASE,
)

# "1.1." / "1.1 " / "1.1. La Parte..." / "1.1.Testo" — full clause reference
# \s* instead of \s+ to handle missing space after the clause number
_CLAUSE_RE = re.compile(r"^(\d+)\.(\d+)\.?\s*(.*)")

# Paragraph is a short, title-like heading (≤ 80 chars, no lowercase start)
_TITLE_RE = re.compile(r"^[A-Z\s\d'\-–:]+$")

_PREAMBLE_ARTICLE_ID  = "0"
_PREAMBLE_TITLE       = "Premesse e disposizioni generali"


def parse_contract_docx(file_bytes: bytes) -> ContractDocument:
    """
    Parse a free-text Word contract.

    Strategy:
    1. Extract all non-empty paragraphs.
    2. First short all-caps paragraph → document title.
    3. Paragraphs matching "Articolo N." → new article.
    4. Paragraphs matching "N.M. text" → numbered clause under current article.
    5. Everything else → unnumbered clause (preamble / prose) under a
       catch-all "Premesse" article created on demand.
    """
    raw_doc = DocxDocument(io.BytesIO(file_bytes))
    paragraphs = [p.text.strip() for p in raw_doc.paragraphs if p.text.strip()]

    if not paragraphs:
        raise ValueError("Il documento Word è vuoto o non contiene testo.")

    contract = ContractDocument(title="", source_format="docx")
    current_article: Article | None = None
    preamble_article: Article | None = None   # lazily created

    def get_or_create_preamble() -> Article:
        nonlocal preamble_article
        if preamble_article is None:
            preamble_article = Article(
                article_id=_PREAMBLE_ARTICLE_ID,
                title=_PREAMBLE_TITLE,
            )
            # Insert preamble before the first real article
            insert_pos = next(
                (i for i, a in enumerate(contract.articles)
                 if a.article_id != _PREAMBLE_ARTICLE_ID),
                len(contract.articles),
            )
            contract.articles.insert(insert_pos, preamble_article)
        return preamble_article

    for para in paragraphs:

        # ── 1. Try article heading ────────────────────────────────────────
        art_m = _ART_RE.match(para)
        if art_m:
            art_id    = art_m.group(1)
            art_title = art_m.group(2).strip()
            current_article = Article(article_id=art_id, title=art_title)
            contract.articles.append(current_article)
            continue

        # ── 2. Try numbered clause (N.M. text) ───────────────────────────
        clause_m = _CLAUSE_RE.match(para)
        if clause_m:
            art_num_in_clause = clause_m.group(1)   # e.g. "1"
            sub_num           = clause_m.group(2)   # e.g. "1"
            clause_text       = clause_m.group(3).strip()

            # If clause belongs to a different article than current, create it
            if current_article is None or current_article.article_id != art_num_in_clause:
                current_article = Article(
                    article_id=art_num_in_clause,
                    title="",
                )
                contract.articles.append(current_article)

            current_article.clauses.append(Clause(clause_id=sub_num, text=clause_text))
            continue

        # ── 3. Document title (first short paragraph, before any article) ─
        if not contract.title and not contract.articles:
            if len(para) <= 80:
                contract.title = para
                continue

        # ── 4. Everything else ────────────────────────────────────────────
        # If we are already inside a numbered article, keep the paragraph there
        # (it's unnumbered prose that continues the article, e.g. a sub-list).
        # Only use the preamble bucket if no real article has started yet.
        if current_article is not None and current_article.article_id != _PREAMBLE_ARTICLE_ID:
            current_article.clauses.append(Clause(clause_id="", text=para))
        else:
            get_or_create_preamble().clauses.append(Clause(clause_id="", text=para))

    if not contract.title and not contract.articles:
        raise ValueError(
            "Nessun contenuto riconoscibile nel documento Word. "
            "Assicurarsi che il file non sia protetto o vuoto."
        )

    return contract
