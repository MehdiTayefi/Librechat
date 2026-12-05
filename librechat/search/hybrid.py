import math
import re
from collections import Counter, defaultdict
from functools import partial

from ..corpus.preprocessing import normalize_persian
from .retrieval import retrieve

FLAG = re.compile(r"(?<![\w-])--?[A-Za-z0-9][A-Za-z0-9-]*(?![\w-])")
FLAG_ALIASES = {
    "grep": (("-r", "--recursive"),),
}
CODE = re.compile(r"`([^`\n]+)`")
COMMAND_WITH_FLAGS = re.compile(
    r"(?<![\w.-])[A-Za-z0-9_.+-]+(?:\s+--?[A-Za-z0-9][A-Za-z0-9-]*)+"
)
COMMAND_AFTER_LABEL = re.compile(r"(?:دستور|فرمان)\s+([A-Za-z0-9_.+-]+)")
STOP_WORDS = set(
    "the a an in on of to for show how i can what this is را با در به چه چطور کنم".split()
)


def documented_flags(command, text):
    examples = " ".join(CODE.findall(text))
    flags = set(FLAG.findall(examples))

    for short, long in FLAG_ALIASES.get(command, ()):
        if short in flags or long in flags:
            flags.update((short, long))

    return flags

def tokens(text):
    text = normalize_persian(text).replace("\u200c", " ").casefold()
    return set(re.findall(r"[^\W_]+", text)) - STOP_WORDS


def explicit_command(query, by_command):
    phrases = CODE.findall(query)
    phrases.extend(COMMAND_WITH_FLAGS.findall(query))
    phrases.extend(COMMAND_AFTER_LABEL.findall(query))
    phrases.append(query.strip())

    for phrase in phrases:
        first_flag = FLAG.search(phrase)
        prefix = phrase[:first_flag.start()] if first_flag else phrase
        command = prefix.strip().casefold()

        if command in by_command:
            return command, set(FLAG.findall(phrase))

    return None, set()


def result_for(doc, score):
    return {
        "text": doc.page_content,
        "metadata": doc.metadata.copy(),
        "score": float(score),
    }


def fuse_rankings(rankings, top_k, *, candidate_ids=None):
    scores = Counter()
    results = {}

    for ranking in rankings:
        for rank, result in enumerate(ranking, start=1):
            key = result["metadata"]["chunk_id"]
            if candidate_ids is not None and key not in candidate_ids:
                continue

            results[key] = result
            scores[key] += 1 / (60 + rank)

    return [
        {**results[key], "score": score}
        for key, score in scores.most_common(top_k)
    ]


def make_hybrid_search(indexed_chunks, index_vectors, model):
    by_command = defaultdict(list)
    postings = defaultdict(list)

    for row, doc in enumerate(indexed_chunks):
        if doc.metadata["source"] != "tldr":
            continue

        command = doc.metadata["command"].casefold()
        by_command[command].append(row)

        for token in tokens(command + " " + doc.page_content):
            postings[token].append(row)

    count = sum(map(len, by_command.values()))
    semantic_search = partial(
        retrieve,
        indexed_chunks=indexed_chunks,
        index_vectors=index_vectors,
        retrieval_model=model,
        source="tldr",
    )

    def lexical_search(query, limit):
        scores = Counter()

        for token in sorted(tokens(query)):
            rows = postings.get(token)
            if rows:
                weight = math.log1p(count / len(rows))
                for row in rows:
                    scores[row] += weight

        return [
            result_for(indexed_chunks[row], score)
            for row, score in scores.most_common(limit)
        ]

    def search(query, *, query_en=None, top_k=5, preserve_english_top=False):
        query = query.strip()
        if not query:
            raise ValueError("پرسش خالی است.")
        if not isinstance(top_k, int) or top_k < 1:
            raise ValueError("top_k باید عدد صحیح مثبت باشد.")

        command, flags = explicit_command(query, by_command)
        if command is not None:
            matching = []
            for row in by_command[command]:
                doc = indexed_chunks[row]
                if flags.issubset(documented_flags(command, doc.page_content)):
                    matching.append(result_for(doc, 1.0))
            return matching[:top_k]

        limit = max(30, top_k)
        english = (query_en or "").strip()
        rankings = [semantic_search(query, top_k=limit)]

        english_results = None
        if english:
            if english == query:
                english_results = rankings[0]
            else:
                english_results = semantic_search(english, top_k=limit)
                rankings.append(english_results)

        rankings.append(lexical_search(f"{query} {english}", limit))

        candidate_ids = None
        if preserve_english_top and english_results is not None:
            candidate_ids = {
                result["metadata"]["chunk_id"]
                for result in english_results[:top_k]
            }

        return fuse_rankings(rankings, top_k, candidate_ids=candidate_ids)

    return search