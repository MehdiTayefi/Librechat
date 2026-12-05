import json
import os
from getpass import getpass


MODEL= "openai/gpt-oss-20b"


def create_client():
    from groq import Groq

    key = (os.getenv("GROQ_API_KEY") or getpass("Groq API key: ")).strip()
    if not key:
        raise ValueError("کلید Groq خالی است.")

    return Groq(api_key=key)


def ask_json(client, name, fields, system, payload):
    from groq import BadRequestError

    request = dict(
        model=MODEL,
        reasoning_effort="low",
        max_completion_tokens=1200,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": name,
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": fields,
                    "required": list(fields),
                    "additionalProperties": False,
                },
            },
        },
    )

    try:
        response = client.chat.completions.create(**request)
    except BadRequestError as exc:
        error = exc.body.get("error") if isinstance(exc.body, dict) else None
        if not isinstance(error, dict) or error.get("code") != "json_validate_failed":
            raise
        response = client.chat.completions.create(**request)

    choice = response.choices[0]
    if choice.finish_reason != "stop" or not choice.message.content:
        raise RuntimeError("مدل خروجی کامل برنگرداند.")

    return json.loads(choice.message.content)

