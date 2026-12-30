# Google ADK Python

The `test-google-adk-python-ubuntu` Evergreen variant runs two independent
tasks. Both use the shared `pre` and `post` hooks and skip Atlas provisioning.
If the project's periodic build selects tasks explicitly, include both tasks.

## Upstream MongoDB unit tests

`test-google-adk-python-unit` fetches the latest commit on
[`google/adk-python` main](https://github.com/google/adk-python/tree/main)
on each run and logs the commit SHA. It runs only
[`tests/unittests/integrations/mongodb/`](https://github.com/google/adk-python/tree/main/tests/unittests/integrations/mongodb).
The suite uses mocks and a fake MongoDB client.

Run from the pipeline repository root with Python 3.10+ and access to GitHub
and PyPI. The fetch step replaces `google-adk-python/adk-python/`, so keep
local edits outside that directory.

```bash
DIR=google-adk-python bash .evergreen/fetch-repo.sh
bash google-adk-python/run-unit-tests.sh
```

The runner uses uv to provision Python 3.11, installs the checkout with the
`mongodb` extra and pytest tools using Google's `constraints-3.11.txt`, and
writes JUnit XML to `google-adk-python/adk-python/results.xml`. Rerun the
second command alone to test the same checkout.

## Published release checks

Run from the repository root with Python 3.10+ and access to PyPI.

```bash
# Check every eligible release
bash google-adk-python/run.sh

# Reproduce a failure for one release
bash google-adk-python/run.sh --version 2.17.1
```

The `test-google-adk-python-releases` task runs `run.sh`. It tests the release
checker itself before inspecting published wheels, without importing ADK.

Each run checks all non-yanked [google-adk releases on PyPI](https://pypi.org/project/google-adk/#history)
from 2.10.0, the first release with the MongoDB extra. This covers multiple
releases between runs and retries missed versions after an outage.

1. Verify the SHA-256 published by PyPI and the package name and version for
   each wheel. A release without a usable wheel fails.
2. Check that the `mongodb` extra declares `pymongo>=4.9,<5`. A change to this
   range requires reviewing the expected dependency in `check_releases.py`.
3. Run Ruff correctness checks on `google/adk/integrations/mongodb/` in the
   wheel. These include syntax errors and undefined names.
4. Resolve `google-adk[mongodb]` and its dependencies for Python 3.11 on
   Ubuntu 22.04 x86-64 with source builds disabled. Check the resolved PyMongo
   version against the expected range.

The task logs each version and returns a failure after processing all releases
if any check failed. These checks cover artifact integrity, code correctness
and dependency compatibility. They do not run upstream integration tests,
security-focused static analysis or dependency vulnerability scans.
