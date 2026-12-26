# CI execution time

One measured option for .github/workflows/ci.yml is to set POETRY_VIRTUALENVS_IN_PROJECT=true for the job and run .venv/bin/python -m pytest after poetry install. Verify the interpreter path across the five Python versions before adoption.

Five consecutive pairs on Cloud Linux, Python 3.12.14 and Poetry 2.5.3 use the same installed project and dependencies. All runs pass 54 tests. Median paired saving is 0.633827868 seconds per job, or 3.16913934 aggregate runner seconds if replicated across five jobs. Parallel elapsed savings depend on the slowest job. Measurements exclude installation and queue time. Hosted runner savings are unverified.

| poetry run pytest (ns) | .venv/bin/python -m pytest (ns) |
|---:|---:|
|2695771831|2387835551|
|2860069064|2075692027|
|2584366961|1950539093|
|2825459250|1970378929|
|2607020919|2191363465|

The only workflow runs distinct Python 3.11 through 3.15 jobs. Each installs Poetry via pipx and dependencies without explicit caching. Cache benefit depends on restore cost and hit rate. PR concurrency cancellation and timeout-minutes are absent and affect superseded or stalled jobs. No duplicate build, forced single-job flag, explicit source compilation, Nix or Cargo steps appear. Both actions use release tags matching actions.lock. Workflow and lock remain unchanged.

## Measurement with Poetry installed in /tmp/26957-poetry

```sh
export VIRTUAL_ENV=$PWD/.venv
/tmp/26957-poetry/bin/poetry --version
python - <<'PY'
import time,subprocess,statistics
def run(cmd):
 t=time.perf_counter_ns()
 p=subprocess.run(cmd.split(),capture_output=True,text=True,check=True)
 dt=time.perf_counter_ns()-t
 assert "54 passed" in p.stdout
 return dt
pairs=[(run('/tmp/26957-poetry/bin/poetry run pytest'),run('.venv/bin/python -m pytest')) for _ in range(5)]
print(pairs,statistics.median(a-b for a,b in pairs))
PY
```
