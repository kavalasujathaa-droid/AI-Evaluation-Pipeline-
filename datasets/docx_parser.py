"""Safe local DOCX parser for question datasets and reference documents.

Security controls:
- Magic-byte ZIP signature validation (`PK\x03\x04`)
- Compressed file size limit (`5 MB`)
- Total decompressed size limit (`25 MB`) and ZIP entry count cap (`500`)
- Rejects macro-enabled files (`.docm` / `vbaProject.bin`), encrypted DOCX, and malformed archives
- Strips/ignores external relationship targets (never fetches remote URLs)
- Treats all extracted text strictly as untrusted data, never instructions
"""

from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass, field
from typing import Any

MAX_DOCX_BYTES = 5 * 1024 * 1024
MAX_DOCX_UNCOMPRESSED_BYTES = 25 * 1024 * 1024
MAX_DOCX_ENTRIES = 500

_QA_Q_RE = re.compile(r"^\s*(?:Q(?:uestion)?\s*\d*\s*[:.)\-])\s*(.+)$", re.IGNORECASE)
_QA_A_RE = re.compile(r"^\s*(?:A(?:nswer)?|Expected(?:\s+Answer)?)\s*[:.)\-]\s*(.+)$", re.IGNORECASE)
_NUM_Q_RE = re.compile(r"^\s*(\d+)[.)]\s+(.+)$")


@dataclass
class DocumentPassage:
    """One extracted passage from a DOCX/text reference document with citation info."""

    passage_id: str
    source_name: str
    heading: str
    location: str
    text: str


@dataclass
class DocxImportResult:
    """Parsed DOCX output supporting both question dataset import and reference documents."""

    source_name: str
    questions: list[dict[str, Any]] = field(default_factory=list)
    passages: list[DocumentPassage] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    full_text: str = ""
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def _validate_docx_archive(data: bytes, filename: str) -> str | None:
    if not data:
        return "Uploaded file is empty."
    if len(data) > MAX_DOCX_BYTES:
        return f"DOCX file exceeds the {MAX_DOCX_BYTES // (1024 * 1024)} MB safety limit."
    if filename.lower().endswith(".docm"):
        return "Macro-enabled Word files (.docm) are rejected for security. Save as .docx."
    if not data.startswith(b"PK\x03\x04"):
        return "Invalid DOCX file signature. Encrypted or corrupted files are not supported."
    try:
        with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
            infos = zf.infolist()
            if len(infos) > MAX_DOCX_ENTRIES:
                return f"DOCX archive contains too many entries ({len(infos)} > {MAX_DOCX_ENTRIES})."
            total_uncompressed = 0
            names = set()
            for info in infos:
                names.add(info.filename.lower())
                total_uncompressed += info.file_size
                if info.flag_bits & 0x1:
                    return "Encrypted/password-protected DOCX files are not supported."
                if total_uncompressed > MAX_DOCX_UNCOMPRESSED_BYTES:
                    return "Decompressed DOCX content exceeds the 25 MB safety limit."
                if "vbaproject.bin" in info.filename.lower():
                    return "Embedded VBA macros detected and rejected for security."
            if "word/document.xml" not in names:
                return "Archive is not a valid Word .docx document (missing word/document.xml)."
    except zipfile.BadZipFile:
        return "Malformed DOCX archive. Could not unzip document safely."
    return None


def _is_heading_style(paragraph: Any) -> bool:
    style_name = ""
    try:
        if paragraph.style and paragraph.style.name:
            style_name = str(paragraph.style.name).lower()
    except Exception:
        style_name = ""
    return "heading" in style_name or style_name == "title"


def _guess_method_for_answer(answer: str) -> str:
    ans = (answer or "").strip()
    if not ans:
        return "auto"
    if re.fullmatch(r"[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?", ans):
        return "numeric"
    if "," in ans and len(ans.split(",")) >= 2:
        return "keyword"
    if len(ans.split()) <= 4:
        return "exact_match"
    return "auto"


def parse_docx_file(data: bytes, filename: str = "document.docx") -> DocxImportResult:
    """Safely parse a `.docx` file into extracted questions and reference passages.

    Extracts:
    - Question/Answer tables
    - `Question:` / `Answer:` paragraph pairs
    - Numbered questions (`1. ...`) with optional following `Answer:` lines
    - Topic sections (headings become `category` / `heading`)
    - Reference passages preserving exact location labels (`Paragraph N`, `Table T, Row R`)
    """
    err = _validate_docx_archive(data, filename)
    if err:
        return DocxImportResult(source_name=filename, errors=[err])

    try:
        from docx import Document
    except ImportError:
        return DocxImportResult(
            source_name=filename,
            errors=["python-docx is not installed. Run: pip install python-docx"],
        )

    try:
        doc = Document(io.BytesIO(data))
    except Exception as exc:
        return DocxImportResult(
            source_name=filename,
            errors=[f"Could not parse DOCX document: {type(exc).__name__}."],
        )

    warnings: list[str] = []
    passages: list[DocumentPassage] = []
    questions: list[dict[str, Any]] = []
    text_parts: list[str] = []

    current_heading = "General knowledge"
    q_counter = 0
    p_counter = 0

    def _add_question(
        prompt: str,
        answer: str,
        category: str,
        location: str,
        explicit_id: str = "",
    ) -> None:
        nonlocal q_counter
        clean_q = (prompt or "").strip()
        if not clean_q:
            return
        q_counter += 1
        clean_a = (answer or "").strip()
        qid_final = explicit_id.strip() if explicit_id and explicit_id.strip() else f"DOCX-{q_counter:03d}"
        questions.append(
            {
                "question_id": qid_final,
                "category": (category or "General knowledge").strip()[:64],
                "prompt": clean_q,
                "expected_answer": clean_a,
                "evaluation_method": _guess_method_for_answer(clean_a),
                "difficulty": "Medium",
                "metadata": {"source_name": filename, "source_location": location},
            }
        )

    # 1. Inspect paragraphs for headings, Q/A pairs, numbered questions, and reference passages
    pending_question: tuple[str, str, str] | None = None  # (prompt, heading, location)
    for idx, para in enumerate(doc.paragraphs, start=1):
        txt = (para.text or "").strip()
        if not txt:
            continue
        loc = f"Paragraph {idx}"
        if _is_heading_style(para):
            if pending_question:
                _add_question(pending_question[0], "", pending_question[1], pending_question[2])
                pending_question = None
            current_heading = txt[:64]
            text_parts.append(f"## {txt}")
            continue

        text_parts.append(txt)
        p_counter += 1
        passages.append(
            DocumentPassage(
                passage_id=f"P-{p_counter:03d}",
                source_name=filename,
                heading=current_heading,
                location=loc,
                text=txt,
            )
        )

        # Check Answer line first if a question is pending
        am = _QA_A_RE.match(txt)
        if am and pending_question:
            _add_question(pending_question[0], am.group(1), pending_question[1], f"{pending_question[2]} / {loc}")
            pending_question = None
            continue

        # Check explicit "Question:" line
        qm = _QA_Q_RE.match(txt)
        if qm:
            if pending_question:
                _add_question(pending_question[0], "", pending_question[1], pending_question[2])
            # Also support inline "Question: ... Answer: ..." in one paragraph
            inline = re.split(r"\s+(?:A(?:nswer)?|Expected)\s*[:\-]\s*", qm.group(1), maxsplit=1, flags=re.IGNORECASE)
            if len(inline) == 2:
                _add_question(inline[0], inline[1], current_heading, loc)
                pending_question = None
            else:
                pending_question = (qm.group(1).strip(), current_heading, loc)
            continue

        # Check numbered question ("1. What is ...?")
        nm = _NUM_Q_RE.match(txt)
        if nm and ("?" in nm.group(2) or len(nm.group(2).split()) >= 3):
            if pending_question:
                _add_question(pending_question[0], "", pending_question[1], pending_question[2])
            pending_question = (nm.group(2).strip(), current_heading, loc)
            continue

    if pending_question:
        _add_question(pending_question[0], "", pending_question[1], pending_question[2])

    # 2. Inspect tables for Q/A columns and reference rows
    for t_idx, table in enumerate(doc.tables, start=1):
        rows_data = [[(cell.text or "").strip() for cell in row.cells] for row in table.rows]
        rows_data = [r for r in rows_data if any(c for c in r)]
        if not rows_data:
            continue

        header_low = [re.sub(r"[\s_\-]+", "_", c.strip().lower()) for c in rows_data[0]]
        id_col = next((i for i, h in enumerate(header_low) if h in {"question_id", "qid", "id", "q_id"}), None)
        q_col = next(
            (
                i for i, h in enumerate(header_low)
                if i != id_col and h in {"question", "prompt", "query", "input", "test_question"}
            ),
            None,
        )
        if q_col is None:
            q_col = next(
                (
                    i for i, h in enumerate(header_low)
                    if i != id_col and not h.endswith("_id") and any(k in h for k in ("question", "prompt", "query", "input"))
                ),
                None,
            )
        a_col = next(
            (i for i, h in enumerate(header_low) if any(k in h for k in ("expected_answer", "expected", "reference", "answer"))),
            None,
        )
        c_col = next((i for i, h in enumerate(header_low) if "category" in h or "topic" in h), None)

        start_row = 1 if (q_col is not None) else 0
        for r_idx, row in enumerate(rows_data[start_row:], start=start_row + 1):
            loc = f"Table {t_idx}, Row {r_idx}"
            row_joined = " | ".join(c for c in row if c)
            if row_joined:
                text_parts.append(row_joined)
                p_counter += 1
                passages.append(
                    DocumentPassage(
                        passage_id=f"P-{p_counter:03d}",
                        source_name=filename,
                        heading=current_heading,
                        location=loc,
                        text=row_joined,
                    )
                )
            if q_col is not None and q_col < len(row):
                q_txt = row[q_col]
                a_txt = row[a_col] if (a_col is not None and a_col < len(row)) else ""
                cat_txt = row[c_col] if (c_col is not None and c_col < len(row) and row[c_col]) else current_heading
                id_txt = row[id_col] if (id_col is not None and id_col < len(row)) else ""
                if q_txt:
                    _add_question(q_txt, a_txt, cat_txt, loc, explicit_id=id_txt)
            elif len(row) == 2 and ("?" in row[0] or row[0].lower().startswith(("what", "how", "why", "who", "when", "where", "calculate", "define"))):
                _add_question(row[0], row[1], current_heading, loc)

    if not questions and passages:
        warnings.append(
            "No structured Q/A pairs or numbered questions were detected. "
            "You can import this file as a Reference Document for Document Evaluation."
        )
    if questions and all(not q["expected_answer"] for q in questions):
        warnings.append(
            "Extracted questions do not include expected answers. "
            "Automatic Verification will verify math/code where possible and mark others Unverified unless evidence is supplied."
        )

    return DocxImportResult(
        source_name=filename,
        questions=questions,
        passages=passages,
        warnings=warnings,
        full_text="\n\n".join(text_parts),
    )


def parse_plain_document(data: bytes, filename: str) -> DocxImportResult:
    """Parse `.txt` or `.md` reference documents safely into cited passages."""
    if not data:
        return DocxImportResult(source_name=filename, errors=["Uploaded document is empty."])
    if len(data) > MAX_DOCX_BYTES:
        return DocxImportResult(source_name=filename, errors=["Document exceeds 5 MB safety limit."])
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return DocxImportResult(source_name=filename, errors=["Document must be UTF-8 encoded."])

    passages: list[DocumentPassage] = []
    heading = filename
    p_counter = 0
    for idx, block in enumerate(re.split(r"\n\s*\n", text), start=1):
        clean = block.strip()
        if not clean:
            continue
        if clean.startswith("#"):
            heading = clean.lstrip("#").strip()[:64] or heading
            continue
        p_counter += 1
        passages.append(
            DocumentPassage(
                passage_id=f"P-{p_counter:03d}",
                source_name=filename,
                heading=heading,
                location=f"Paragraph {idx}",
                text=clean,
            )
        )
    return DocxImportResult(source_name=filename, passages=passages, full_text=text)
