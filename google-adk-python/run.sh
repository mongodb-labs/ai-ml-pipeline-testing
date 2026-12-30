#!/bin/bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"
. ../.evergreen/utils.sh

"$(find_python3)" -m venv .venv
source .venv/bin/activate
export_ssl_cert_file
python -m pip install --only-binary=:all: packaging==25.0 ruff==0.14.10 uv==0.9.18

python -m unittest test_releases
python -u check_releases.py "$@"
