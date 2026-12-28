# Google ADK Python release checks

Run from the repository root with Python 3.10+ and access to PyPI.

```bash
# Check every eligible release
bash google-adk-python/run.sh

# Reproduce a failure for one release
bash google-adk-python/run.sh --version 2.17.1
```

The script installs the checking tools in a local virtual environment and runs
the offline tests first. It never installs or imports Google ADK.

## What runs in CI

Evergreen runs `test-google-adk-python-releases` on the
`test-google-adk-python-ubuntu` variant. The shared `pre` hook assumes the AWS
role, checks out the pipeline and fetches test secrets. The task runs
`google-adk-python/run.sh` without provisioning Atlas, then the shared `post`
hook runs teardown. The project's periodic build controls scheduling. If it
selects variants explicitly, include this variant.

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
