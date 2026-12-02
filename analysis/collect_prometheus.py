"""Collect hourly success/error counters from Prometheus query_range."""
from __future__ import annotations

import argparse
import csv
import json
import logging
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

LOG = logging.getLogger("collect_prometheus")
QUERIES = {
    "sucesso": "sum(increase(mecaniqa_api_requests_success_total[1h]))",
    "erro": "sum(increase(mecaniqa_api_requests_error_total[1h]))",
}


def parse_time(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def query_range(base_url: str, query: str, start: datetime, end: datetime, step: str) -> dict[float, float]:
    params = urllib.parse.urlencode({"query": query, "start": start.timestamp(), "end": end.timestamp(), "step": step})
    url = f"{base_url.rstrip('/')}/api/v1/query_range?{params}"
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError) as exc:
        raise RuntimeError(f"Falha HTTP consultando Prometheus: {exc}") from exc
    if payload.get("status") != "success":
        raise RuntimeError(f"Prometheus retornou erro: {payload}")
    result = payload.get("data", {}).get("result", [])
    values: dict[float, float] = {}
    for series in result:
        for stamp, value in series.get("values", []):
            values[float(stamp)] = values.get(float(stamp), 0.0) + float(value)
    return values


def collect(base_url: str, start: datetime, end: datetime, step: str, output: Path) -> int:
    if end <= start:
        raise ValueError("O fim deve ser posterior ao início")
    LOG.info("Coleta: início=%s fim=%s passo=%s", start.isoformat(), end.isoformat(), step)
    series = {name: query_range(base_url, query, start, end, step) for name, query in QUERIES.items()}
    stamps = sorted(set(series["sucesso"]) | set(series["erro"]))
    if not stamps:
        LOG.warning("Prometheus não retornou observações")
    if stamps != sorted(stamps):
        raise ValueError("Timestamps fora de ordem")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["timestamp", "sucesso", "erro"])
        for stamp in stamps:
            writer.writerow([datetime.fromtimestamp(stamp, timezone.utc).isoformat(), series["sucesso"].get(stamp, 0.0), series["erro"].get(stamp, 0.0)])
    coverage = (stamps[-1] - stamps[0]) / 3600 if len(stamps) > 1 else 0
    LOG.info("Observações=%d cobertura=%.1fh arquivo=%s", len(stamps), coverage, output)
    if coverage < 72:
        LOG.warning("COLETA INCOMPLETA: cobertura de %.1f h; são necessárias pelo menos 72 h", coverage)
    return len(stamps)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:9090")
    parser.add_argument("--start", help="ISO 8601; padrão: agora menos 72 horas")
    parser.add_argument("--end", help="ISO 8601; padrão: agora")
    parser.add_argument("--step", default="1h")
    parser.add_argument("--output", type=Path, default=Path("data/raw/serie_temporal_3dias.csv"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    end = parse_time(args.end) if args.end else datetime.now(timezone.utc)
    start = parse_time(args.start) if args.start else end - timedelta(hours=72)
    collect(args.url, start, end, args.step, args.output)


if __name__ == "__main__":
    main()
