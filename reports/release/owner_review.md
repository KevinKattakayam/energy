# Owner decisions before opening the draft PR

| Exact paths | Decision and recommendation | Effect |
|---|---|---|
| `data/processed/academic_complete.csv`, `data/processed/boys_hostel_complete.csv`, `data/processed/dining_hall_complete.csv`, `data/processed/facilities_complete.csv`, `data/processed/girls_hostel_complete.csv`, `data/processed/lecture_hall_complete.csv`, `data/processed/library_complete.csv` | Retain as committed legacy sequence fixtures. They contain fabricated timestamps, occupancy counts and electrical readings. Approve continued publication with the README warning. | Removing them would break fixture training and provisional sequence tests. Their existing Git history would remain. |
| `data/processed/academic_vertex_ai.csv`, `data/processed/boys_hostel_vertex_ai.csv`, `data/processed/dining_hall_vertex_ai.csv`, `data/processed/facilities_vertex_ai.csv`, `data/processed/girls_hostel_vertex_ai.csv`, `data/processed/lecture_hall_vertex_ai.csv`, `data/processed/library_vertex_ai.csv` | Retain as deprecated, already tracked scientific history. Occupancy, power and transformed columns are present. The legacy training approach has leakage risks. | Excluding these from a new commit leaves the tracked exports in the branch. Removing them would require an explicit deletion decision and would leave Git history intact. |
| `reports/phase3/peak_event_predictions.csv`, `reports/phase3/combined_peak_event_predictions.csv` | Owner instructed exclusion of both files. Aggregate metrics and binned reliability remain public, with a separate validated public manifest. | Original files remain local. The original manifest retains its case-file hash, and public aggregates are independently checked. |
| `reports/provenance/publisher_metadata.json` | Retain public author and institution attribution from the dataset publisher. | Removing the captured metadata would weaken provenance and the offline release verification procedure. |
| `.github/workflows/tests.yml` | Authorize push and PR triggers along with the draft PR. | A push and draft PR can run hosted checks. Current evidence covers the local commands only. |
| `README.md` | Review the dataset CC0 attribution and source-code licensing statement. Retain it as written unless separately authorizing a source-code license. | CC0 applies to the publisher dataset. The candidate assigns no software license. |

The legacy insight reports, training summary, Vertex AI notes and mutating utility scripts are marked deprecated in the publication inventory. They remain in the base commit and are outside the supported workflow.

After the owner approves the above decisions and the draft review operation, run these commands from the repository root:

```bash
git switch -c release/historical-forecasting
git --literal-pathspecs add --pathspec-from-file=reports/release/proposed_staging_manifest.txt
git diff --cached --check
git diff --cached --stat
git commit -m "Add reproducible historical energy forecasting research release"
git push -u origin release/historical-forecasting
gh pr create --repo KevinKattakayam/energy --base main --head release/historical-forecasting --draft --title "Add reproducible historical energy forecasting research release" --body-file reports/release/proposed_pull_request.md
```

Approval must explicitly include branch creation, allowlisted staging, committing, pushing, opening the draft against main and the hosted CI triggered by those events. Merge and deployment are separate decisions. The draft must prominently disclose the security gate.
