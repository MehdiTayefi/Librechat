import re
import unicodedata

from ..documents import Document

PERSIAN_LETTERS = str.maketrans("يك", "یک")
BIDI_MARKS = str.maketrans("", "", "\u200e\u200f\u202a\u202b\u202c\u202d\u202e")
PDF_GLYPHS = str.maketrans({"\u036c": "ی", "\u0377": "ک", "\u037a": "ک", "\u037d": "گ"})
PERSIAN_WORD = r"[\u0620-\u063f\u0641-\u064a\u066e-\u06d3]+"
PDF_SUFFIX = re.compile(rf"([\u036c\u0377]+)({PERSIAN_WORD})")
PDF_WORDS = re.compile(r"[A-Za-z][A-Za-z0-9./-]*(?:[ \t]+[A-Za-z0-9][A-Za-z0-9./-]*)*|\S+")
LEADING_PUNCTUATION = re.compile(r"^([.،؛:؟!]+)(.+)$")


def normalize_persian(text):
    text = unicodedata.normalize("NFC", text)
    return text.translate(PERSIAN_LETTERS).translate(BIDI_MARKS)


def strip_extra_whitespace(text):
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def pdf_uses_visual_word_order(pdf_docs):
    page = next((doc for doc in pdf_docs if doc.metadata["page"] == 16), None)
    if page is None:
        return False

    for line in page.page_content.splitlines():
        if "تولد" in line and "بخش" in line:
            return line.index("بخش") < line.index("تولد")
    return False


def clean_pdf(text, visual_word_order):
    lines = []
    for line in text.splitlines():
        if visual_word_order and re.search(PERSIAN_WORD, line):
            line = line.replace("\u036c\u037aی", "یکی")
            line = PDF_SUFFIX.sub(r"\2\1", line)
            words = PDF_WORDS.findall(line)
            line = " ".join(LEADING_PUNCTUATION.sub(r"\2\1", word) for word in reversed(words))
        lines.append(line.translate(PDF_GLYPHS))
    return strip_extra_whitespace(normalize_persian("\n".join(lines)))


def prepare_documents(documents: list[Document]) -> tuple[list[Document], list[dict]]:
    pdf_docs = [doc for doc in documents if doc.metadata["source"] == "pdf"]
    visual_word_order = pdf_uses_visual_word_order(pdf_docs)
    clean_documents = []
    seen_stallman_texts = {}
    duplicate_stallman_pages = []

    for doc in documents:
        metadata = doc.metadata.copy()
        source = metadata["source"]
        text = doc.page_content

        if source == "pdf":
            text = clean_pdf(text, visual_word_order)
        elif source in {"linuxbook", "wikipedia_fa"}:
            text = strip_extra_whitespace(normalize_persian(text))
        elif source == "stallman_archive":
            text = strip_extra_whitespace(text)
            if text in seen_stallman_texts:
                duplicate_stallman_pages.append({
                    "path": metadata["path"],
                    "same_as": seen_stallman_texts[text],
                })
                continue
            seen_stallman_texts[text] = metadata["path"]

        clean_documents.append(Document(text, metadata))

    return clean_documents, duplicate_stallman_pages
