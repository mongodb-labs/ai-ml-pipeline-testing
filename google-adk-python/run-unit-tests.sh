#!/bin/bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"
. ../.evergreen/utils.sh
. ./config.env
cd "$REPO_NAME"
echo "Testing Google ADK revision $(git rev-parse HEAD)"

# Bootstrap uv separately because Evergreen's system Python can be older than ADK requires.
"$(find_python3)" -m venv .venv-tools
source .venv-tools/bin/activate
export_ssl_cert_file
python -m pip install 'uv==0.14.0'

# Install the checkout and just the test tools needed for the MongoDB suite.
uv venv --python 3.11 --allow-existing .venv
uv pip install --python .venv/bin/python -c constraints-3.11.txt \
    -e '.[mongodb]' pytest pytest-asyncio pytest-mock

.venv/bin/python -m pytest -v tests/unittests/integrations/mongodb/ --junitxml=results.xml
