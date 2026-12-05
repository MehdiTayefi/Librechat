from io import BytesIO
from pathlib import Path, PurePosixPath
from urllib.parse import quote
from urllib.request import Request, urlopen
from zipfile import ZipFile

from lxml import html
from pypdfium2 import PdfDocument

from ..documents import Document


LINUXBOOK_URL = "https://linuxbook.ir/all.html"
WIKI_PAGE = "https://fa.wikipedia.org/wiki/"
WIKI_HTML = "https://fa.wikipedia.org/w/rest.php/v1/page/"
TLDR_REPO = "https://github.com/tldr-pages/tldr"
TLDR_ARCHIVE = TLDR_REPO + "/releases/latest/download/tldr-pages.en.zip"


def download(url):
    http_request = Request(url, headers={"User-Agent": "LibreChat-Dataset/0.1"})
    with urlopen(http_request, timeout=30) as response:
        return response.read()


def read_html(data, selector="//body", fallback_title=""):
    tree = html.fromstring(data, parser=html.HTMLParser(encoding="utf-8"))
    title = tree.xpath("normalize-space(//title)") or fallback_title
    matches = tree.xpath(selector)
    content = matches[0] if matches else tree
    for node in content.xpath(".//script | .//style"):
        node.drop_tree()
    return title, content.text_content().strip()


def load_pdf(data_dir: Path) -> list[Document]:
    pdf_docs = []
    pdf_path = data_dir / "justforfun_persian.pdf"
    pdf = PdfDocument(pdf_path)
    try:
        for page_number, page in enumerate(pdf, start=1):
            text_page = page.get_textpage()
            try:
                pdf_docs.append(Document(
                    page_content=text_page.get_text_range(),
                    metadata={
                        "source": "pdf",
                        "title": "فقط برای تفریح",
                        "path": (Path("data") / pdf_path.relative_to(data_dir)).as_posix(),
                        "page": page_number,
                    },
                ))
            finally:
                text_page.close()
                page.close()
    finally:
        pdf.close()

    return pdf_docs


def load_stallman(data_dir: Path) -> list[Document]:
    html_dir = data_dir / "html"
    html_files = sorted(html_dir.glob("*.html"))

    if not html_files:
        raise FileNotFoundError(f"فایل HTML در {html_dir} پیدا نشد.")

    stallman_docs = []
    for path in html_files:
        title, text = read_html(path.read_bytes(), fallback_title=path.stem)
        stallman_docs.append(Document(text, {
            "source": "stallman_archive",
            "title": title,
            "path": (Path("data") / path.relative_to(data_dir)).as_posix(),
        }))

    return stallman_docs


def load_linuxbook() -> list[Document]:
    title, text = read_html(download(LINUXBOOK_URL), fallback_title="لینوکس و زندگی")
    linuxbook_docs = [Document(text, {
        "source": "linuxbook",
        "title": title,
        "url": LINUXBOOK_URL,
    })]

    return linuxbook_docs


def load_wikipedia() -> list[Document]:
    wiki_titles = [
        "ریچارد استالمن",
        "لینوس توروالدز",
        "لینوکس",
        "پروژه گنو",
        "نرم‌افزار آزاد",
        "بنیاد نرم‌افزار آزاد",
    ]

    wiki_docs = []
    for title in wiki_titles:
        slug = quote(title.replace(" ", "_"))
        _, text = read_html(download(WIKI_HTML + slug), fallback_title=title)
        wiki_docs.append(Document(text, {
            "source": "wikipedia_fa",
            "title": title,
            "url": WIKI_PAGE + slug,
        }))

    return wiki_docs


def load_tldr() -> list[Document]:
    command_docs = []
    with ZipFile(BytesIO(download(TLDR_ARCHIVE))) as archive:
        for name in sorted(archive.namelist()):
            path = PurePosixPath(name)
            platform = path.parent.name
            if path.suffix != ".md" or platform not in {"linux", "common"}:
                continue

            markdown = archive.read(name).decode("utf-8")
            title = markdown.splitlines()[0].removeprefix("# ").strip()
            command_docs.append(Document(markdown, {
                "source": "tldr",
                "title": title,
                "command": title,
                "platform": platform,
                "url": f"{TLDR_REPO}/blob/main/pages/{platform}/{quote(path.name)}",
            }))

    return command_docs


def load_documents(data_dir: Path) -> list[Document]:
    return (
        load_pdf(data_dir)
        + load_stallman(data_dir)
        + load_linuxbook()
        + load_wikipedia()
        + load_tldr()
    )
