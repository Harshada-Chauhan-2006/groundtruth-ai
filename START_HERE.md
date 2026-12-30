# Phase 1: setup, step by step (Windows PowerShell)

## 1. Unzip
Right-click the zip > Extract All. Choose `C:\Users\<your name>\Projects`.
Avoid OneDrive folders, which can interfere with virtual environments.
You should end up with `Projects\groundtruth-ai\START_HERE.md`.
If you see `groundtruth-ai\groundtruth-ai`, use the inner folder.

If you already created this folder by following the chat steps, extract to a
different place first, so nothing is overwritten by accident.

## 2. Check your tools
    py --list
    code --version
    git --version
    docker --version
    Get-PSDrive C

"Not recognized" means missing or not on PATH. Docker can wait until Phase 11.
Install only what is missing, then close and reopen PowerShell:

    winget install -e --id Python.Python.3.12
    winget install -e --id Microsoft.VisualStudioCode
    winget install -e --id Git.Git

## 3. Open the project
    cd $HOME\Projects\groundtruth-ai
    code .

In VS Code, open a terminal with Terminal > New Terminal.

## 4. Create and activate a virtual environment
It is a private set of libraries for this project only.

    py -3.12 -m venv .venv
    Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
    .\.venv\Scripts\Activate.ps1

Expected: the prompt starts with `(.venv)`.

## 5. Install libraries
    python -m pip install --upgrade pip
    pip install -r requirements.txt

- PyMuPDF reads PDFs.
- python-dotenv loads settings from a `.env` file (used later).
- pytest runs automated tests.

## 6. Verify
    python verify_setup.py
    python -m pytest

Expected: your Python 3.12 version, `Groundtruth AI setup OK`, and `1 passed`.

## 7. Save your first version
    git init
    git add .
    git commit -m "Phase 1: project setup"

If Git asks who you are, run these with your own details, then commit again:

    git config --global user.name "Your Name"
    git config --global user.email "you@example.com"

## What the folders are for
- backend: API and processing logic
- frontend: Streamlit dashboard
- evaluation: metrics and golden dataset
- tests: automated tests
- data, vector_store: your local files (kept out of Git)
- docs: diagrams and report
- .github/workflows: CI, added later
