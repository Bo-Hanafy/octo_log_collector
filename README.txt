Octo Log Collector

Octo Log Collector is a cross-platform Python tool that collects logs from Linux and Windows, applies optional filters, and exports them in structured formats for analysis.

🚀 Features

Collects system logs from Linux (/var/log/*) and Windows (wevtutil).

Keyword filtering for quick search (error, failed password, etc.).

Export to JSON or CSV.

Supports "follow" mode for live log monitoring on Linux.

Limits number of collected Windows events for performance.

Lists candidate log paths on Linux

Installation

Clone the repository:

git clone https://github.com/Bo-Hanafy/octo-log-collector.git
cd octo-log-collector

Usage 🛠️

Run the script:

python octo_log_collector.py [OPTIONS] => windos

python3 octo_log_collector.py [OPTIONS] => linux

Options:



Options 	              Description	                                  Example
-f, --filter <keyword>	Keyword filter (case-insensitive).	-f error
-o, --output <format>	Output format: json or csv. Defaults to json.	-o csv
--out-file <filename>	Output filename. Defaults to: logs_<os>_<timestamp>.json/csv.	--out-file results.json
--follow	Linux only: Follow mode (like tail -f). Blocks until Ctrl+C.	--follow
--max-events <n>	Windows only: Max events per channel. Default: 200.	--max-events 500
--list-paths	Linux only: List candidate log file paths (no collection).	--list-paths
-h, --help	Show help message.	-h

📌 Examples:

Collect logs from Linux with no filters, output JSON:

python octo_log_collector.py

Collect logs with keyword filter “error”, output CSV:

python octo_log_collector.py -f error -o csv

Collect logs and save to a custom file:

python3 octo_log_collector.py --out-file my_logs.json

Live follow Linux logs (tail -f mode):

python3 octo_log_collector.py --follow






