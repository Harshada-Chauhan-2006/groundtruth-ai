# Phases 3 to 15 (Windows Command Prompt)

Run everything inside the `groundtruth-ai` folder with `(.venv)` active.
The code is all here. Still study one phase at a time, and commit after each:
`git add .` then `git commit -m "Phase N"`.

## Before you start
    pip install -r requirements.txt
    python -m pytest
The download is large. Expected: all tests pass.

## Phase 3: chunks and embeddings
A chunk is a short piece of a page. Overlap repeats a little text so ideas are
not cut apart. An embedding is a vector; similar meanings give similar vectors.
Read `chunker.py` and `embedding_service.py`. Try:

    python -c "from backend.services.embedding_service import Embedder as E; v=E('sentence-transformers/all-MiniLM-L6-v2').encode(['a dog','a puppy','a tax form']); print(v.shape, v[0]@v[1], v[0]@v[2])"

The first run downloads the model. Expect shape (3, 384), and dog/puppy
scoring higher than dog/tax form.

## Phase 4: retrieval
FAISS finds the nearest vectors. BM25 matches keywords. Hybrid merges both
rankings. A reranker re-reads the best 20 and re-sorts them.
Read `retrieval_service.py`. You will try it in Phase 9.
Note: indexes are rebuilt for each request (vectors are cached). This is fine
for a few documents, but slow for many.

## Phase 5: answers (optional LLM)
Install Ollama from ollama.com, then pull a small model from its library:

    ollama pull <model-name>
    copy .env.example .env
    notepad .env

Set `OLLAMA_MODEL=<model-name>`. Without it, search and evaluation still work.

## Phase 6: metrics
Example: 2 correct passages exist and results are [wrong, right, wrong].
- Recall@3 = 1 found of 2 = 0.5
- MRR: first correct at position 2, so 1/2 = 0.5. Averaged over questions.
- nDCG@3 = (1/log2(3)) / (1 + 1/log2(3)) = 0.387
- Faithfulness: if 3 of 4 claims are supported, that is 0.75.
- Answer relevance: does the answer address the question asked?
`answer_eval.py` asks your LLM for a 0 to 10 rating. It is NOT Ragas and is
only a rough judge. Run it from Python with `score_answer(question, passages)`.
It is not yet shown in the dashboard.

## Phase 7: golden dataset
1. Put 2 or 3 PUBLIC PDFs in `evaluation\datasets\corpus`. Upload the same
   files in the dashboard (Phase 8).
2. In Evaluation Centre, add questions. Copy the exact sentence from the PDF
   and tick the box only after checking it. Start with 20, grow to 100.
3. Run `python run_experiments.py`. It writes `docs\results.md`.
4. Write your recommendation and explain the five failing queries yourself.

## Phases 8 and 9: run the app
Terminal 1:

    uvicorn backend.main:app --reload

API docs: http://127.0.0.1:8000/docs
Terminal 2 (first run `.venv\Scripts\activate.bat`):

    streamlit run frontend\app.py

Upload a PDF, open Retrieval Inspector, compare dense, hybrid and rerank.
The API has no login, so keep it on your own computer.

## Phase 10: tests and regression gate
    python -m pytest -v
    python regression_check.py --update-baseline
    python regression_check.py
Expected: PASS. To demonstrate failure, set CHUNK_SIZE=100 and CHUNK_OVERLAP=0
in `.env` and run again. It fails only if recall really drops. Then remove them.

## Phase 11: Docker
Install Docker Desktop, start it, then:

    docker --version
    copy .env.example .env
    docker compose up --build

Skip the copy if you already have `.env`. `up` starts both services and
`--build` rebuilds images. Open http://localhost:8501. Stop with Ctrl+C, then
`docker compose down`. Data stays in volumes (`down -v` deletes it).

## Phase 12: AWS S3
This stage backs up PDFs to S3. It does not deploy the app to a server.
1. Create a budget alert, then a private bucket with Block Public Access on.
2. Create an IAM identity whose policy allows only this:

    {"Version":"2012-10-17","Statement":[{"Effect":"Allow",
     "Action":["s3:PutObject","s3:DeleteObject"],
     "Resource":"arn:aws:s3:::YOUR-BUCKET/pdfs/*"}]}

3. Install the AWS CLI and sign in (`aws configure sso` or `aws configure`).
4. Set `S3_BUCKET` in `.env`. Upload a PDF and check the bucket.
Docker does not see your AWS sign-in by default, so test S3 outside Docker.

## Phase 13: GitHub and CI
Create an empty repository on GitHub, then:

    git branch -M main
    git remote add origin https://github.com/YOUR-NAME/groundtruth-ai.git
    git push -u origin main

Check the Actions tab. Commit the golden set, corpus and baseline so the gate
is active. To block bad merges, require the CI check in branch protection.

## Phase 14: documentation
`docs\architecture.md` has the diagrams. Add your screenshots, `results.md`
and test output. Write the report from real results only.

## Phase 15: resume and interviews
Do this after you have results. Practise: Why hybrid search? What is nDCG?
Why label text spans and not chunk IDs? Retrieval failure or answer failure?
