#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# 🐙 Octo Log Collector (final)
# Created by Mohamed Hanafy
#
# Description:
#  - Cross-platform log collector for Linux (files) and Windows (Event Logs)
#  - Supports keyword filtering, JSON/CSV output, and simple "follow" (tail) mode for Linux files
#  - Designed as a portfolio-ready project (CV / GitHub)
#
# Usage examples:
#  python3 octo_log_collector.py -o json
#  python3 octo_log_collector.py -f error -o csv
#  python3 octo_log_collector.py --follow -f "failed password"
#

import os
import sys
import platform
import json
import csv
import time
import argparse
import subprocess
from datetime import datetime
from typing import List, Dict, Any, Optional

# -------------------------
# Banner (Big octopus)
# -------------------------
def print_banner(project_name: str = "Octo Log Collector", creator: str = "Mohamed Hanafy"):
    banner = r"""
                                ____  ____ 
                           .-""'    `'    `""-.
                         .'  .-'''''-  -  -  -`.
                        /   /  .-'''-.  .-'''-. \
                       ;   ;  /  .-.  \/  .-.  \ ;
                       |   | |  /   \    /   \ | |
                       ;   ; | |  O  |  |  O  | ; ;
                        \   \ \ \   / /\ \   / / /
                         `.  `.`\`-' /  \ `-'/'.'
                           `-._/`---'    `---'\_.-'
                         ________  ________  ________
                        /  ____  \/  ____  \/  ____  \
                       /__/ __/__/__/ __/__/__/ __/__/|
                       |  / /  |  | / /  |  | / /  | |
                       | /_/   |  |/ /   |  |/ /   | |
                       |______/  /______/  /______/  |
                       | Octo-Logger: Collect & Filter |
                       | Created by: {} |
                       '--------------------------------'
    """.format(creator)
    print(banner)
    print(f"[+] {project_name} starting... ({datetime.utcnow().isoformat()} UTC)\n")


# -------------------------
# Helpers
# -------------------------
def now_ts() -> str:
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")


def match_filter(line: str, keyword: Optional[str]) -> bool:
    if not keyword:
        return True
    return keyword.lower() in line.lower()


# -------------------------
# Linux collectors
# -------------------------
def collect_linux_files(paths: List[str], keyword: Optional[str], tail: bool = False, follow_interval: float = 1.0) -> List[Dict[str, Any]]:
    """
    Collect logs from given file paths.
    If tail==True: enters a follow loop (blocking) and yields appended lines until interrupted.
    Otherwise returns all matching lines.
    """
    results: List[Dict[str, Any]] = []

    for p in paths:
        if not os.path.exists(p):
            # skip missing files (not an error)
            continue

        if tail:
            # Follow the file (like tail -F)
            try:
                with open(p, "r", errors="ignore") as fh:
                    # go to end
                    fh.seek(0, os.SEEK_END)
                    print(f"[~] Following {p} (press Ctrl+C to stop)...")
                    while True:
                        line = fh.readline()
                        if not line:
                            time.sleep(follow_interval)
                            continue
                        line = line.rstrip("\n")
                        if match_filter(line, keyword):
                            entry = {"source": p, "timestamp": now_ts(), "line": line}
                            print_entry_console(entry)
                            results.append(entry)
            except KeyboardInterrupt:
                print("\n[!] Follow interrupted by user.")
            except Exception as e:
                print(f"[!] Error following {p}: {e}")
        else:
            # static read - read file and collect matching lines
            try:
                with open(p, "r", errors="ignore") as fh:
                    for ln in fh:
                        ln = ln.rstrip("\n")
                        if match_filter(ln, keyword):
                            results.append({"source": p, "timestamp": now_ts(), "line": ln})
            except Exception as e:
                print(f"[!] Error reading {p}: {e}")

    return results


# -------------------------
# Windows collectors
# -------------------------
def collect_windows_events(keyword: Optional[str], max_events_per_channel: int = 200) -> List[Dict[str, Any]]:
    """
    Use wevtutil (Windows) to query event logs.
    Note: wevtutil must be available and script must run with appropriate privileges for some channels.
    """
    channels = ["System", "Application", "Security"]
    collected: List[Dict[str, Any]] = []

    for ch in channels:
        cmd = ["wevtutil", "qe", ch, "/c:{}".format(max_events_per_channel), "/f:text"]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
            output = proc.stdout
            if not output:
                continue
            # wevtutil outputs events separated by blank lines - we will chunk by double newline
            events = [e.strip() for e in output.split("\n\n") if e.strip()]
            for ev in events:
                if match_filter(ev, keyword):
                    collected.append({
                        "source": f"EventLog:{ch}",
                        "timestamp": now_ts(),
                        "line": ev.replace("\r", "\\r").replace("\n", " | ")
                    })
        except FileNotFoundError:
            print("[!] wevtutil not found; Windows event collection requires running on Windows with wevtutil available.")
            break
        except Exception as e:
            print(f"[!] Error querying Windows Event Log channel {ch}: {e}")

    return collected


# -------------------------
# Save functions
# -------------------------
def save_json(records: List[Dict[str, Any]], filename: str) -> None:
    try:
        with open(filename, "w", encoding="utf-8") as fh:
            json.dump(records, fh, indent=2, ensure_ascii=False)
        print(f"[+] Saved {len(records)} records to {filename} (JSON).")
    except Exception as e:
        print(f"[!] Failed to save JSON: {e}")


def save_csv(records: List[Dict[str, Any]], filename: str) -> None:
    if not records:
        # nothing to write, but create an empty file with header
        with open(filename, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["source", "timestamp", "line"])
        print(f"[+] Created empty CSV {filename}.")
        return

    # determine keys (we use source, timestamp, line)
    keys = ["source", "timestamp", "line"]
    try:
        with open(filename, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=keys)
            writer.writeheader()
            for rec in records:
                writer.writerow({k: rec.get(k, "") for k in keys})
        print(f"[+] Saved {len(records)} records to {filename} (CSV).")
    except Exception as e:
        print(f"[!] Failed to save CSV: {e}")


# -------------------------
# Console pretty print
# -------------------------
def print_entry_console(entry: Dict[str, Any]) -> None:
    src = entry.get("source", "")
    ts = entry.get("timestamp", now_ts())
    line = entry.get("line", "")
    # short output
    print(f"[{ts}] {src}: {line}")


# -------------------------
# CLI / Main
# -------------------------
def determine_default_linux_paths() -> List[str]:
    # Common log files to examine (extendable)
    paths = [
        "/var/log/auth.log",    # Debian/Ubuntu auth
        "/var/log/secure",      # RHEL/CentOS auth
        "/var/log/syslog",      # general syslog
        "/var/log/messages",    # some distros
        "/var/log/nginx/access.log",
        "/var/log/nginx/error.log",
        "/var/log/apache2/access.log",
        "/var/log/apache2/error.log"
    ]
    # return only those that exist
    return [p for p in paths if os.path.exists(p)]


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="🐙 Octo Log Collector - Cross-platform log collection & export")
    p.add_argument("-f", "--filter", help="Keyword filter (case-insensitive). Example: 'error' or 'Failed password'", default=None)
    p.add_argument("-o", "--output", help="Output format: json or csv", choices=["json", "csv"], default="json")
    p.add_argument("--out-file", help="Output filename (defaults to logs_<os>_<timestamp>.(json|csv))", default=None)
    p.add_argument("--follow", help="Follow (tail) mode for Linux files (blocks, Ctrl+C to exit)", action="store_true")
    p.add_argument("--max-events", help="Max events per Windows channel to retrieve (default 200)", type=int, default=200)
    p.add_argument("--list-paths", help="List candidate Linux log paths that will be scanned", action="store_true")
    return p.parse_args()


def main():
    args = parse_args()
    print_banner()

    system = platform.system()
    timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    out_file = args.out_file
    if not out_file:
        out_file = f"logs_{system}_{timestamp}.{args.output}"

    print(f"[+] Platform detected: {system}")
    print(f"[+] Filter keyword: {args.filter!r}" if args.filter else "[*] No filter keyword provided (collecting all matching lines).")
    print(f"[+] Output file: {out_file}")
    if args.follow and system != "Linux":
        print("[!] Follow mode is supported only on Linux files. Ignoring --follow for non-Linux platform.")

    all_records: List[Dict[str, Any]] = []

    if system == "Linux":
        candidates = determine_default_linux_paths()
        if args.list_paths:
            print("[*] Candidate log paths to be scanned:")
            for c in candidates:
                print(" -", c)
            return

        if not candidates:
            print("[!] No standard log files found on this system. You may provide paths manually or check permissions.")
        else:
            print(f"[+] Will scan {len(candidates)} log files.")
        # collect (static) or follow
        if args.follow:
            # follow will block and print new lines, and also add to all_records in runtime
            try:
                recs = collect_linux_files(candidates, args.filter, tail=True)
                # collect_linux_files in follow mode appends to results; but it's blocking loop
                # after interrupt we may have recs appended
                all_records.extend(recs)
            except KeyboardInterrupt:
                print("\n[!] Follow stopped by user.")
        else:
            recs = collect_linux_files(candidates, args.filter, tail=False)
            all_records.extend(recs)

    elif system == "Windows":
        recs = collect_windows_events(args.filter, max_events_per_channel=args.max_events)
        all_records.extend(recs)

    else:
        print("[!] Unsupported OS for collection.")
        return

    # final dedupe step: simple unique lines by (source + line)
    seen = set()
    unique_records: List[Dict[str, Any]] = []
    for r in all_records:
        key = (r.get("source", ""), r.get("line", ""))
        if key not in seen:
            seen.add(key)
            unique_records.append(r)

    # Save
    if args.output == "json":
        save_json(unique_records, out_file)
    else:
        save_csv(unique_records, out_file)

    print("[+] Done. Summary:")
    print(f"    Collected records: {len(all_records)}")
    print(f"    Unique records:    {len(unique_records)}")
    print(f"    File: {out_file}")


if __name__ == "__main__":
    main()
