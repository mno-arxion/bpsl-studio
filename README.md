# BPSL Studio

BPSL Studio is a local browser tool for defining a deterministic workflow and checking its event logs. It distinguishes completed cases, valid unfinished cases, and cases that break a workflow rule.

## Run locally

Install Python 3.12 or newer. On Windows, double-click `Start BPSL Studio.cmd`. You can also run `python app.py` from the repository folder and open [BPSL Studio](http://127.0.0.1:8765/).

Choose **Procurement** and select **Check conformance** to see all three outcomes. Edit the process specification or event log to try another case. The app accepts text, CSV, and JSON logs.

See the [study guide](docs/study.md) for the test commands and the study objectives.
