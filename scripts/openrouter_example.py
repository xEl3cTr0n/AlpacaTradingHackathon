"""Run one OpenRouter chat completion using the existing OpenAI client."""

import argparse
import os
import sys

from openai import APIConnectionError, APIError, AuthenticationError, OpenAI


def main() -> int:
    parser = argparse.ArgumentParser(description="Send one prompt to OpenRouter")
    parser.add_argument(
        "prompt", nargs="?", default="Explain implied volatility in one sentence."
    )
    parser.add_argument(
        "--model", default="openrouter/free", help="OpenRouter model slug"
    )
    args = parser.parse_args()
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        print(
            "OPENROUTER_API_KEY is missing. Create a key at https://openrouter.ai/keys and set it in your environment.",
            file=sys.stderr,
        )
        return 2
    try:
        with OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=key,
            timeout=45,
            max_retries=1,
        ) as client:
            response = client.chat.completions.create(
                model=args.model, messages=[{"role": "user", "content": args.prompt}]
            )
        content = response.choices[0].message.content if response.choices else None
        if not content:
            print("OpenRouter returned an empty response.", file=sys.stderr)
            return 1
        print(content)
        return 0
    except AuthenticationError:
        print(
            "OpenRouter rejected the API key. Check your key and try again.",
            file=sys.stderr,
        )
    except APIConnectionError:
        print(
            "Could not connect to OpenRouter. Check your connection and retry.",
            file=sys.stderr,
        )
    except APIError as error:
        print(
            f"OpenRouter request failed (HTTP {error.status_code}). Check the model, limits and account credits.",
            file=sys.stderr,
        )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
