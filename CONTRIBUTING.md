# Contributing

Run the tests with Python 3.10+:

    python -m pip install -e .
    python -m unittest discover -s tests -v

New adapters must default to preview, require explicit apply, provide a recovery strategy and document irreversible effects. Tests must use temporary workspaces, not personal directories or production services. Never commit checkpoint data, tokens, browser profiles or credentials.
