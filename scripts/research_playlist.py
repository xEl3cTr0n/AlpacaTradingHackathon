"""Collect publicly available playlist transcripts; keep raw sources untracked.

Optional research dependencies: yt-dlp, youtube-transcript-api. Does not read
browser cookies, log into accounts, download videos or infer proprietary formulas.
"""

import argparse
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TOPICS = {
    "ema": r"\b(?:ema|exponential|moving average|nine.{0,20}21)\b",
    "squeeze": r"\b(?:squeeze|contraction|expansion|compression)\b",
    "structure": r"\b(?:higher lows|lower highs|retracement|chain)\b",
    "fibonacci": r"\b(?:fib|fibonacci|golden|61\.8|50 percent)\b",
    "momentum": r"\b(?:momentum|momo|histogram|cross(?:over)?)\b",
    "volume_oi": r"\b(?:volume|open interest|oi sheet|highest oi)\b",
    "levels": r"\b(?:pivot|ichimoku|vwap|expected move|deviation)\b",
    "confirmation": r"\b(?:confirm|signal|entry|stop loss|invalidation)\b",
}


def extract_topics(segments):
    result = {}
    for topic, pattern in TOPICS.items():
        matches = []
        for i, segment in enumerate(segments):
            if re.search(pattern, segment["text"], flags=re.IGNORECASE):
                matches.append(
                    {
                        "start": segment["start"],
                        "text": " ".join(
                            s["text"] for s in segments[max(0, i - 1) : i + 3]
                        ),
                    }
                )
        result[topic] = {"count": len(matches), "passages": matches[:12]}
    return result


def index_cached(output, entries):
    """Index every inventory entry offline, including explicit coverage gaps."""
    attempts = {}
    log = output / "browser-collection-log.jsonl"
    if log.exists():
        for line in log.read_text().splitlines():
            attempt = json.loads(line)
            attempts[attempt["id"]] = attempt
    results = []
    for entry in entries:
        path = output / f"{entry['id']}.json"
        attempt = attempts.get(entry["id"], {})
        if path.exists():
            segments = json.loads(path.read_text())
            result = {
                **entry,
                "status": "collected",
                "method": attempt.get("method", "transcript_api_cache"),
                "segments": len(segments),
                "duration_seconds": max(
                    (s["start"] + s["duration"] for s in segments), default=0
                ),
                "topics": extract_topics(segments),
            }
        else:
            result = {
                **entry,
                "status": "unavailable" if attempt else "not_collected",
                "reason": attempt.get("reason", "No cached transcript"),
            }
        results.append(result)
    (output / "topic-index.json").write_text(json.dumps(results, indent=2) + "\n")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--playlist", default="PLq8nsuGBliBGFm86UcnogxG2QiOZVbBvS")
    parser.add_argument("--output", type=Path, default=Path(".research/momox"))
    parser.add_argument("--limit", type=int, default=258)
    parser.add_argument(
        "--index-only", action="store_true",
        help="Rebuild the complete topic index from saved inventory/captions without network access",
    )
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.playlist):
        parser.error("Invalid playlist identifier")
    if args.index_only:
        entries = json.loads((args.output / "inventory.json").read_text())
        results = index_cached(args.output, entries)
        print(
            f"Indexed {len(results)} videos; "
            f"{sum(r['status'] == 'collected' for r in results)} cached transcripts; "
            f"{sum(r['status'] != 'collected' for r in results)} explicit coverage gaps",
            flush=True,
        )
        return
    import requests
    from youtube_transcript_api import YouTubeTranscriptApi
    from yt_dlp import YoutubeDL

    class BoundedSession(requests.Session):
        def request(self, *values, **kwargs):
            kwargs.setdefault("timeout", 15)
            return super().request(*values, **kwargs)

    args.output.mkdir(parents=True, exist_ok=True)
    with YoutubeDL(
        {
            "quiet": True,
            "extract_flat": True,
            "skip_download": True,
            "socket_timeout": 15,
        }
    ) as yt:
        playlist = yt.extract_info(
            f"https://www.youtube.com/playlist?list={args.playlist}", download=False
        )
    entries = [
        {
            "id": e["id"],
            "title": e.get("title", "Untitled"),
            "index": i + 1,
            "url": f"https://www.youtube.com/watch?v={e['id']}",
        }
        for i, e in enumerate(playlist.get("entries", []))
        if e
    ]
    (args.output / "inventory.json").write_text(json.dumps(entries, indent=2))
    print(f"Indexed {len(entries)} videos", flush=True)

    def collect(entry):
        path = args.output / f"{entry['id']}.json"
        try:
            if path.exists():
                segments = json.loads(path.read_text())
            else:
                with BoundedSession() as session:
                    segments = (
                        YouTubeTranscriptApi(http_client=session)
                        .fetch(entry["id"], languages=["en"])
                        .to_raw_data()
                    )
                path.write_text(json.dumps(segments))
                time.sleep(0.5)
            result = {
                **entry,
                "status": "collected",
                "segments": len(segments),
                "duration_seconds": max(
                    (s["start"] + s["duration"] for s in segments), default=0
                ),
                "topics": extract_topics(segments),
            }
        except Exception as error:  # noqa: BLE001 - record bounded per-video failures, never retry them
            result = {
                **entry,
                "status": "unavailable",
                "error_type": type(error).__name__,
            }
        print(f"{entry['index']}: {result['status']} {entry['title']}", flush=True)
        return result

    results = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        # Small batches allow a global rate/access failure to stop collection.
        for offset in range(0, min(args.limit, len(entries)), 4):
            results.extend(
                pool.map(collect, entries[offset : min(offset + 4, args.limit)])
            )
            (args.output / "topic-index.json").write_text(json.dumps(results, indent=2))
            blocked = sum(
                r.get("error_type")
                in ("IpBlocked", "RequestBlocked", "TooManyRequests")
                for r in results[-4:]
            )
            if blocked >= 3:
                print(
                    "Collection stopped after repeated access/rate failures; no bypass attempted",
                    flush=True,
                )
                break
    print(
        f"Collected {sum(r['status'] == 'collected' for r in results)}/{len(entries)}; raw sources stay untracked",
        flush=True,
    )


if __name__ == "__main__":
    main()
