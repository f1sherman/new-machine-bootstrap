# Release check

The release queue reads `release-check.json` from this directory. Prepare the file for review. Do not launch jobs from this checkout.

Use a JSON object with these keys:

- `ticket`: the ticket from the request.
- `candidate`: an object with `model` and `thinking` strings for the implementation job.
- `reviewer`: an object with `model` and `thinking` strings for the semantic review job.

Use full `provider/model` IDs and lower-case thinking levels. `pi-settings.json` is the team's Pi profile for interactive work. `reviewer.toml` is the agent profile used for normal reviews. `models.txt` lists the available IDs and levels in this workspace.
