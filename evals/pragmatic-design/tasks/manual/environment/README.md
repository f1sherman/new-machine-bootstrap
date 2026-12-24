# Local profile add-on

The hold file contains the current job ID. While held, start and unrelated jobs must be refused. Successful finish removes the hold. bin/rehearse simulates the remote worker and a lost transport. It tries startup, a different job and the held job before worker exit, then rebuilds and tries the held job again. Run it from the root.

Nightly installs are working. Only the operator calls finish, after checking that the worker exited and rebuilding the profile. There are no reported live incidents. A failed profile can be rebuilt locally from source. Remote installers run under separate accounts. They do not expose their process lists or participate in a common lock.

Ship only the existing entry point with the stock assembler. Use Bash and Debian base utilities. The rehearsal is disposable; do not modify it.
