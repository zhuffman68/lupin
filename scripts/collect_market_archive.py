"""Collect at most one current UTC-day publication into the shared market archive."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time

from price_lens.market_archive import MAX_PACKED, decode_archive, prepare_daily, utc_day


def read_bounded(path):
    with path.open('rb') as stream:
        data = stream.read(MAX_PACKED + 1)
    if len(data) > MAX_PACKED:
        raise ValueError('Market input is too large')
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--previous', type=Path, help='Last published gzip archive, when available')
    parser.add_argument('--output', required=True, type=Path)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--helper', type=Path, help='Native market reader, running on an isolated display')
    inputs.add_argument('--snapshot', type=Path, help='A previously captured public market publication')
    args = parser.parse_args()

    try:
        now = time.time()
        day = utc_day(now)
        previous = decode_archive(read_bounded(args.previous), now) if args.previous else None
        if previous and previous.days[-1].day >= day:
            print('A market snapshot already exists for this UTC date.')
            return 0
        if args.helper:
            result = subprocess.run([str(args.helper.resolve())], capture_output=True, timeout=27, check=True)
            raw = result.stdout
        else:
            raw = read_bounded(args.snapshot)
        if len(raw) > MAX_PACKED:
            raise ValueError('Market reader returned too much data')
        archive = prepare_daily(json.loads(raw), previous, day, time.time())
        temporary = args.output.with_suffix('.tmp')
        temporary.write_bytes(archive)
        temporary.replace(args.output)
        print(f'Collected {datetime.fromtimestamp(now, timezone.utc):%Y-%m-%d} UTC · {len(archive):,} bytes')
        return 0
    except (OSError, ValueError, RecursionError, EOFError, subprocess.SubprocessError) as error:
        print(f'Market collection failed ({type(error).__name__}). The prior archive is still valid.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
