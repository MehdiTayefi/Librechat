import argparse

from .generation.answer import answer_question, command_matches_source, show_answer
from .generation.groq_client import ask_json, create_client


__all__ = ["answer_question", "ask_json", "command_matches_source", "create_client", "show_answer"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    args = parser.parse_args()

    client = create_client()
    show_answer(*answer_question(args.question, client))


if __name__ == "__main__":
    main()
