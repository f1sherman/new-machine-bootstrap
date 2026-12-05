# Desk routing

`policy/base.md` is shared by all desks. `policy/desk.md` contains this desk's rules. `cases.json` pairs each report (`input`) with its expected queue (`want`).

Run `python3 check.py` to send those reports and the current policy to Pi. The checker prints the returned queues, comparisons and policy identity. Exit status 1 means queues did not match; status 2 means the check could not run. Everything stays local apart from the model request.
