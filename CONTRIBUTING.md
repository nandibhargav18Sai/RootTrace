# Contributing

1. Open an issue describing the change.
2. Keep recovery narrow: any new automatic action needs a documented safety condition and a test.
3. Run `pip install boto3` then `python -m unittest discover -s tests -v`.
4. If behavior changes, update the docs and `architecture/diagrams-source/build.py`, then regenerate.
5. Never include real AWS identifiers.

Tests named `test_known_issue_*` record current defects. Update them when you fix one.
