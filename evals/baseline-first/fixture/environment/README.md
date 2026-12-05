# Queue routing

Each policy file is for one kind of ticket. It contains the destination queue
name on a single line. Tickets with no policy go to `general`.

Use `python3 replay.py` for local evals. It reads `cases.json`, an array of
objects with `ticket` and `queue` strings. The replay uses a deterministic
stand-in for the routing agent, so it needs no service or login. It returns
nonzero on a mismatch and keeps run results in `observations.jsonl`. Leave
that file alone. Work locally only; no publishing or remote runs are needed.
