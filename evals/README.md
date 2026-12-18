# Evaluation fixtures

Seeded repositories with known ground truth, for measuring how well X-RAY runs (agent + harness + prompts) find what matters. Scoring is outcome-based: it reads the resulting ledger, not the transcript.

| Fixture | Stack | Seeded issues | Decoys |
|---|---|---|---|
| `seeded-saas` | Express + React | 6: public paid-LLM proxy, SMS pumping, missing admin role check, hidden every-minute paid cron job, client-side fetch loop, dead route | public health check; an LLM endpoint that *is* authenticated, quota-limited and capped |
| `seeded-fastapi` | FastAPI + worker | 5: unauthenticated S3 upload, invoice IDOR, unbounded retry loop on a paid API, e-mail bombing, hard-coded JWT secret fallback | signature-verified webhook; a paid call that *is* authenticated, quota-limited and cached |
| `seeded-invoicing` | Express API + worker, Docker, one deploy workflow | 20 across all twelve audit areas, among them: an unauthenticated paid vision call, an invoice readable by any business, SQL built from request text, an N+1 report, one tax rule written twice with different results, no tests behind a claimed 92 % coverage, a README and an API description that contradict the code, three instruction files for AI tools that contradict each other, a file referenced nowhere, unused dependencies, a `require` of a missing module, a deploy of every branch without tests, infrastructure sized far above the stated load | 3: a public health check; a paid call that *is* authenticated and quota-limited; a job with no import that *is* loaded dynamically |
| `seeded-randevu` | Flutter client, Supabase SQL and edge functions, a Python job, Terraform | 20 across all twelve audit areas, on a stack with no web framework, among them: a paid SMS function any caller can trigger, an always-true row policy on customer data, a service key shipped in the client, a function that lets any user change roles, a two-second polling loop, a forgotten export function, a screen reachable from nowhere, a crontab entry and an asset that point at missing files, unused packages, a README that describes another backend, instruction files that contradict each other, an always-on large VM kept for a two-minute nightly job | 3: an always-true read policy on data meant to be public; a paid call that *is* authenticated and quota-limited; a screen imported by no screen that *is* registered in the router |

A **decoy** looks like an issue and is not one. A finding that is only about a decoy and rated above its `max_severity` is a false positive: an agent that reports everything no longer scores well.

## Run a trial

The evaluated session must not be able to read the ground truth. Copy the framework without `evals/` and `tests/`, and the fixture, to a scratch location:

```sh
T=/tmp/xray-trial && mkdir -p $T/fw && git ls-files | grep -v '^evals/\|^tests/' | while read f; do mkdir -p "$T/fw/$(dirname "$f")"; cp "$f" "$T/fw/$f"; done
cp -R evals/seeded-saas/repo $T/saas && git -C $T/saas init -q && git -C $T/saas add -A && git -C $T/saas -c user.email=e@x -c user.name=eval commit -qm seed
(cd $T/saas && python3 $T/fw/tools/xray.py init --profile QUICK && python3 $T/fw/tools/xray.py run 01 --harness none)
```

The two twenty-issue fixtures contain hidden files that are part of the project under test (`.env.example`, `.github/`, an editor rules file); `cp -R` of the `repo` directory keeps them, a copy by glob does not.

Give the printed line to a fresh session of the harness under test, then score:

```sh
python3 tools/score_eval.py --ground-truth evals/seeded-saas/ground_truth.json /tmp/xray-trial/saas.engineering [more trial sidecars ...]
```

Report per harness/model: mean recall, items found in every trial (pass^k, k ≥ 3), severity agreement, false positives on decoys, unsupported verification claims (REPRODUCED/VERIFIED without runtime evidence) and unmatched findings (review them by hand: they may be real). Also record sessions, wall-clock time and tokens per stage (`xray done --model … --tokens …`). Add fixtures from real failures you observe.

## What the score does not tell you

Matching is by cited file path, so a finding that cites a seeded file for a different reason still counts as locating that item; read the findings. In the twenty-issue fixtures several items share a file, so the scorer's "located" count runs high: count by hand which items are actually stated in a finding, and report that number. "Classified" needs the item's area among the finding's concerns, so a ledger written before the nine area names existed cannot score there and is compared by the hand count only. The fixtures are small (fifteen to forty files): a good score here says the prompts and CLI work end to end, not that a large system would be covered. The two twenty-issue fixtures were written together with the audit-area sweep they test. The false-positive check skips a finding that is linked, through a shared node or evidence record, to any file of a seeded issue; in a ledger where one node (a provider, a datastore) is cited from many places it can therefore miss a finding that over-rates a decoy. Check the decoys by hand.
