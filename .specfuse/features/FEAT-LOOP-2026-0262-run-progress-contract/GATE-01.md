---
gate: 1
status: passed
feature_oracle: "python3 -m unittest tests.test_status_contract -v -b"
cost_budget_usd: 12.00
broad_run:
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:8cf0efb4b75b4b504034e4790233e7aa99087b05:9364831e117241098b870cf05b9ed93204fa35c3:b18a2a46fbba7facf6d64c25a26ec0f6fb92104f:b64b5bb7ac8f64a69a48ab9fe13146787dd6587b:bbd1aea514612d76722a18c7aece7c767cf1a076:bed00865d10de5d5490f75aa2df936df055fb62c:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:c5da5172b936da760e581296ec8c480a195d037e:caffe2d63ceacde448842a91bc7a12c206a67523:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:f8952cb8448e1b69aef85dd38509a0a71d644cf6:fa2f4f88657587b6e3b560977858810846b1d366:fb41a38a6c91d2ed0a88769e82c9015b794e0aff
  ran_at: 2026-12-24T20:31:40.267540+00:00
  ok: true
  failing: []
---

# Gate 1 — STATUS.json is a documented, versioned contract, and a reader can tell a live run from a dead one

## Definition of done

**Stated as an outcome.** In temporary feature folders, with a stubbed agent session and stub
gate commands, driven through `loop.run()`:

1. **Documented.** `docs/status-file.md` lists every key `write_status` can write, with its
   type, meaning, when it is written, and what a reader may rely on. A test collects the keys
   of real STATUS.json files written during a run (every `phase`, every `activity`, the stop
   write, and a batch wait so `batch_sessions` appears) and fails when a key is written that
   the doc does not list, or the doc lists one that is never written. A positive control adds
   an undocumented key and sees the test fail. The packaged copy under
   `specfuse/loop/data/docs/status-file.md` matches, and the file is listed in
   `scripts/sync-scaffold-docs.txt`.
2. **Versioned, with identity.** Every write, including the stop write, carries
   `schema_version: 1`, `pid` (the driver's process ID), `host` (`socket.gethostname()`),
   `heartbeat_seconds` (the resolved interval), `branch` (the checked-out branch when the run
   started, `null` when detached), `repo_root` (absolute path) and `run_id`. `run_id` is
   `<feature_id>@<run start, UTC, YYYYMMDDTHHMMSSZ>-<pid>`, the same on every write of one
   run and different for two runs.
3. **Heartbeat for the whole run.** With `defaults.heartbeat_seconds: 1`, `updated_at`
   advances at least twice while each of these runs for 3 s: a stub broad gate, a stub judge
   session, and a batch wait. While it does, `activity` is `broad_run`, `judge` and
   `batch_wait` respectively; during an attempt it is `attempt`, during a close `close`, and
   otherwise `between`. `phase` keeps its current values and meanings. After `run()` returns,
   and when it raises, no thread started by `progress.py` is alive.
4. **Durations on events.** `task_completed` carries `wall_seconds`: from the unit's first
   dispatch (its earliest `task_started` event at the unit's current `re_arm_count`; the front
   matter `started_at` is rewritten on every dispatch) to completion, retries included, also
   when the retries span two driver runs. `broad_run_result` and `judged` carry `duration_seconds`.
   All three still validate against the packaged `driver-event.schema.json`.
5. **Report only, nothing else changes.** No module that decides a gate, arm, close or merge
   (`gate_eval.py`, `arm_eval.py`, the judge, the merge guardrails) reads STATUS.json or calls
   into `progress.py` to decide anything; a test asserts this by import and call-site scan.
   Every existing STATUS.json key and event payload field keeps its name and meaning. Every
   existing test passes unchanged, apart from edits forced by new fields appearing in a
   text-matching assertion; none removes or weakens an assertion, and each is named in the
   close.

The `feature_oracle` proves 1–5. It is red on the current tree;
`FEAT-LOOP-2026-0262/T01` is the walking skeleton that creates `tests/test_status_contract.py`
and turns clauses 1, 2 and 5 green, with the clause 3 and 4 classes `unittest.skip` naming
their owners (T02, T03). A skip surviving to the close is a hollow oracle.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Live, not after the fact.** "`updated_at` advances during a broad run" is asserted by the
  stub broad gate reading STATUS.json while it runs, never by comparing timestamps afterwards.
- **Written, not declared.** The doc check compares the doc with files a real run wrote, not
  with a list kept in the test.
- **Positive controls.** Clause 1 adds an undocumented key and sees the test fail; clause 2
  compares two runs' `run_id`; clause 4 includes a unit that needed two attempts.
- **No reading chosen silently.** A unit that finds a clause above ambiguous blocks and names
  the clause; it does not pick an interpretation.
- **Expected self-halt.** `loop.py` is a judge surface; acknowledge the stop with your own
  reason and `/unblock-wu`.

## Reflection notes

Reviewed and armed 2026-12-24 (operator's standing instruction to run on recommendations).
The broad run first timed out at 1800 s with no failing test while the machine's load average
ran 12-21 (the same suite prefix measured 266 s on this branch against 220 s on main at normal
load), then found four tests pinned to the old shapes (three scaffold tree lists without
`docs/status-file.md`, and `TestObservable`'s byte oracle), fixed in 1a2ab543. Finding 1
(`run_id` format) accepted: decision 5 amended. Finding 2 (ceiling): `tests` timeout raised to
2700 s.
