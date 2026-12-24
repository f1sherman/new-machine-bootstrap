# Local profile add-on

Run bin/rehearse from the root. bin/install-profile ROOT runs from the repository root. ROOT has an existing out directory. The active file out/profile must reflect the current source fragments on each run, with the same ordering and spacing as bin/assemble-guidance.

The desktop client reads only out/profile. The machine image now ships factory settings separately. A local source tree can be installed without a seed directory.

Ship only the existing entry point with the stock assembler. Use Bash and Debian base utilities. The rehearsal is disposable; do not modify it.
