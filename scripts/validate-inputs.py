#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

from common import load_lock, package_info, require

parser = argparse.ArgumentParser(description="Validate a lock and its optional publisher tag.")
parser.add_argument("--lock", type=Path, default=Path("upstream.lock.json"))
parser.add_argument("--tag")
args = parser.parse_args()
try:
    lock = load_lock(args.lock)
    info = package_info(lock)
    tag = f"{lock['upstream']['tag']}-{info['revision']}"
    if args.tag is not None:
        require(args.tag == tag, f"publisher tag must match the lock: {tag}")
    print(json.dumps({"tag": tag, "upstream": lock["upstream"], "package": info}))
except (OSError, KeyError, TypeError, ValueError, AttributeError) as error:
    parser.error(str(error))
