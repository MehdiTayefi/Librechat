from .pipeline import open_search
from .corpus.preprocessing import normalize_persian

TOP_K = 30

COMMAND_CASES = [
    ("چقدر فضای خالی روی دیسک دارم؟", "show available disk space on mounted filesystems", "df"),
    ("حجم این پوشه چقدره؟", "show total disk usage of the current directory", "du"),
    ("چقدر رم آزاد دارم؟", "show available RAM and swap memory", "free"),
    ("چطور داخل فایل دنبال یک عبارت بگردم؟", "search for a text pattern inside a file", "grep"),
    ("چطور فایل را بر اساس اسمش پیدا کنم؟", "find files recursively by filename", "find"),
    ("چطور فایل‌های مخفی پوشه را ببینم؟", "list all files including hidden files", "ls"),
    ("نسخهٔ هستهٔ در حال اجرا چیه؟", "print the running Linux kernel release", "uname"),
]

ARTICLE_CASES = [
    ("آزادی صفرم نرم‌افزار آزاد یعنی چه؟", "نرم‌افزار آزاد", ("آزادی صفرم", "آزادی اجرا")),
    ("چه کسی پروژهٔ گنو را آغاز کرد؟", "پروژه گنو", ("ریچارد استالمن", "ریچارد ماتیو استالمن")),
    ("خالق هستهٔ لینوکس کیست؟", "لینوکس", ("لینوس توروالدز",)),
]


def first_rank(results, match):
    return next(
        (rank for rank, result in enumerate(results, start=1) if match(result)),
        None,
    )


def normalized(text):
    return " ".join(normalize_persian(text).replace("\u200c", " ").split())


def article_matches(result, title, markers):
    metadata = result["metadata"]
    if metadata.get("source") != "wikipedia_fa":
        return False
    if normalized(metadata.get("title", "")) != normalized(title):
        return False

    text = normalized(result["text"])
    return any(normalized(marker) in text for marker in markers)


def rank_text(rank):
    return str(rank) if rank is not None else f">{TOP_K}"


def print_summary(label, ranks):
    print(f"\n{label}")
    for k in (1, 5):
        hits = sum(rank is not None and rank <= k for rank in ranks)
        print(f"Hit@{k}: {hits}/{len(ranks)} ({hits / len(ranks):.0%})")


def main():
    search = open_search()
    persian_ranks = []
    english_ranks = []
    article_ranks = []

    for query_fa, query_en, command in COMMAND_CASES:
        def matches_command(result):
            return result["metadata"].get("command") == command

        fa_results = search(query_fa, source="tldr", top_k=TOP_K)
        en_results = search(query_en, source="tldr", top_k=TOP_K)
        fa_rank = first_rank(fa_results, matches_command)
        en_rank = first_rank(en_results, matches_command)
        persian_ranks.append(fa_rank)
        english_ranks.append(en_rank)

        print(
            f"{query_fa} | مرجع {command} | "
            f"فارسی {rank_text(fa_rank)} | انگلیسی {rank_text(en_rank)}"
        )

    for query, title, markers in ARTICLE_CASES:
        results = search(query, top_k=TOP_K)
        rank = first_rank(results, lambda result: article_matches(result, title, markers))
        article_ranks.append(rank)
        print(f"{query} | مرجع {title} | رتبه {rank_text(rank)}")

    print_summary("دستورها با پرسش فارسی", persian_ranks)
    print_summary("دستورها با بازنویسی انگلیسی", english_ranks)
    print_summary("پرسش‌های مفهومی فارسی", article_ranks)


def evaluate_hybrid():
    search = open_search(hybrid=True)
    ranks = []

    for query_fa, query_en, command in COMMAND_CASES:
        results = search(query_fa, query_en=query_en, top_k=TOP_K)
        rank = first_rank(
            results,
            lambda result: result["metadata"].get("command") == command,
        )
        ranks.append(rank)
        print(f"{query_fa} | مرجع {command} | ترکیبی {rank_text(rank)}")

    print_summary("جست‌وجوی ترکیبی دستورها", ranks)

def evaluate_reranking():
    from .search.hybrid import documented_flags

    search = open_search(hybrid=True)
    ranks = []

    for query_fa, query_en, command in COMMAND_CASES:
        results = search(
            query_fa,
            query_en=query_en,
            top_k=5,
            preserve_english_top=True,
        )
        rank = first_rank(
            results,
            lambda result: result["metadata"].get("command") == command,
        )
        ranks.append(rank)
        rank_label = str(rank) if rank is not None else ">5"
        print(f"{query_fa} | مرجع {command} | رتبه {rank_label}")

    print_summary("رتبه‌بندی مجدد پنج نتیجهٔ انگلیسی", ranks)

    print("\nتطابق دقیق دستور و فلگ")
    for command, flag in [("df", "-h"), ("grep", "-r")]:
        query = f"{command} {flag}"
        results = search(query)
        verified = any(
            result["metadata"].get("command") == command
            and flag in documented_flags(command, result["text"])
            for result in results
        )
        print(f"{query} | {'شاهد پیدا شد' if verified else 'شاهد پیدا نشد'}")

if __name__ == "__main__":
    main()