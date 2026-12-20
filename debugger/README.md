# CRAI Visual Debugger

The debugger runs the **current core services** with a fictional evidence description and displays every step's function, input, output, status, and duration in a self-contained HTML page.

## Run it

From the project root:

```powershell
.\.venv\Scripts\python.exe -m debugger.trace_runner --open
```

By default, the viewer is written to `outputs/debugger/trace.html`. Add `--open` to open it in your default browser. You can change the input values:

```powershell
python -m debugger.trace_runner `
  --description "Quarterly administrative account reviews are recorded." `
  --query "account access" `
  --objective-id "AC.L2-3.1.1[a]" `
  --review-status pending `
  --open
```

Choose an invalid objective ID to see the validation failure step. Review status is an explicit debugger option and only changes the temporary workspace created for the trace.

## Steps shown

1. Load and validate the read-only regulatory corpus.
2. Initialize a fictional workspace in a temporary directory.
3. Validate and add the supplied evidence description.
4. Search the entire regulatory corpus using the supplied query.
5. Run the trained local family recommender (or show it as blocked if its artifact is absent).
6. Validate the selected objective and create a pending mapping.
7. Optionally apply an explicit review status to the temporary mapping.
8. Reload the persisted workspace snapshot.
9. Calculate deterministic metrics from that same snapshot.
10. Summarize the full objective matrix and generate draft PDF/DOCX outputs.

The current debugger runs the local model when its artifact exists, along with analytics and report generation. It does not call an LLM or run a Streamlit app. It never edits `data/workspace/organization.json`; the temporary workspace is removed when the trace finishes. Generated HTML is ignored by Git.
