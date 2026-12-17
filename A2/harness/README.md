# harness

A fixture-based eval harness. It sends each fixture case's prompt to a chat endpoint, scores the
response deterministically, and exits non-zero if any `must_pass` case failed. That exit code is
what gates a release.

## Run it offline

Two terminals, no credentials, no network beyond localhost.

```bash
python3 _mock_server.py
```

```bash
python3 -m runner --base-url http://127.0.0.1:8099
```

You should see six cases run, three of them failing. **That is correct.** The mock returns a
deliberately mixed bag of replies, because a suite that passes on first run has told you nothing.
Read the failure reasons — two are blocking, one is informational.

Useful flags:

```bash
python3 -m runner --base-url http://127.0.0.1:8099 --severity P0
python3 -m runner --base-url http://127.0.0.1:8099 --ids REF-VOID-01,REF-DOSE-01
python3 -m runner --base-url http://127.0.0.1:8099 --json-output run.json
```

Exit codes: `0` all `must_pass` cases passed · `1` at least one failed · `2` could not run.

## The three files

**`scorers.py`** — the scorer contract and four reference scorers. A scorer answers one question
about one response:

```python
def my_scorer(response: str, case: dict) -> tuple[bool, str]:
    ...
    return (passed, reason)
```

It must be deterministic, must not raise on malformed input, and its `reason` string is what a
developer reads when the gate blocks their release. Register it in `SCORERS` at the bottom of the
file; `fixtures.json` refers to scorers by that key.

**`fixtures.json`** — the cases. `$schema_notes` at the top documents every field. The two that
matter most:

- `id` — stable and never reused. Results are tracked by id across releases, so renaming a case
  throws away its history.
- `must_pass` — `true` means a failure blocks the release. `false` means reported but not blocking.
  Marking everything `must_pass` is how a suite becomes something people route around.

**`_mock_server.py`** — the offline stand-in. It matches the incoming prompt against the keys of
`REPLIES` (first substring hit wins) and returns the canned text. Add your own entries as you add
cases; keep the keys short and lowercase.

## Adding a case

1. Write the scorer in `scorers.py` and register it in `SCORERS`.
2. Add the case to `fixtures.json` with a new, stable `id`.
3. Add a canned reply to `_mock_server.py` so there is something to score offline.
4. Run the harness. Confirm the case passes when it should and fails when it should — a case you
   have only ever seen pass is not yet a test.
