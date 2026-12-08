"""Command line.

    python -m pipeline            run on the exports in data/raw
    python -m pipeline --sample   run on the made-up tenders in data/sample
    python -m pipeline fetch      only download the geography files
    python -m pipeline register   add new exports in data/raw to manifest.csv
"""
import argparse
import sys

from .config import real_config, sample_config
from .fetch import fetch
from .ingest import export_files
from .quality import QualityError
from .register import register
from .run import run


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m pipeline", description=__doc__.splitlines()[0])
    parser.add_argument("command", nargs="?", default="run", choices=["run", "fetch", "register"])
    parser.add_argument("--sample", action="store_true", help="use the made-up sample tenders")
    args = parser.parse_args(argv)
    cfg = sample_config() if args.sample else real_config()

    if args.command == "register":
        register(cfg)
        return 0
    if args.command == "run" and not export_files(cfg.raw_dir):
        print(f"No exports in {cfg.raw_dir}.\nDownload them from the portal (see data/raw/README.md), "
              "or try the pipeline with: python -m pipeline --sample", file=sys.stderr)
        return 2
    fetch(cfg)
    if args.command == "fetch":
        return 0
    try:
        run(cfg)
    except QualityError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
