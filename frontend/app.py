import os

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API = os.getenv("API_URL", "http://127.0.0.1:8000")
st.set_page_config(page_title="Groundtruth AI", layout="wide")


def call(method: str, path: str, **kwargs):
    try:
        response = requests.request(method, API + path, timeout=600, **kwargs)
    except requests.RequestException:
        st.error("Cannot reach the backend. Is it running?")
        st.stop()
    if not response.ok:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        st.error(f"{response.status_code}: {detail}")
        st.stop()
    return response.json() if response.content else None


def search_form(key):
    with st.form(key):
        question = st.text_input("Question")
        a, b, c = st.columns(3)
        top_k = a.slider("Top-K", 1, 20, 5)
        mode = b.selectbox("Search mode", ["dense", "hybrid"])
        rerank = c.checkbox("Rerank")
        if st.form_submit_button("Search") and question:
            return {"question": question, "top_k": top_k, "mode": mode, "rerank": rerank}
    return None


def show_passages(passages):
    if not passages:
        st.info("No passages found.")
    for p in passages:
        with st.expander(f"{p['document']}, page {p['page']} (score {p['score']})"):
            st.text(p["text"])


def runs_table():
    return pd.DataFrame([
        {"run": r["id"], **r["config"],
         **{m: r["results"][m] for m in ("recall", "mrr", "ndcg", "seconds")}}
        for r in call("GET", "/runs")])


page = st.sidebar.radio("Groundtruth AI", [
    "Overview", "Document Library", "Ask Your Documents", "Retrieval Inspector",
    "Evaluation Centre", "Experiment Comparison", "System Information"])
st.title(page)

if page == "Overview":
    stats, runs = call("GET", "/stats"), runs_table()
    a, b, c, d = st.columns(4)
    a.metric("Documents", stats["documents"])
    b.metric("Chunks", stats["chunks"])
    c.metric("Questions", stats["queries"]["total"])
    d.metric("Evaluation runs", stats["runs"])
    seconds = stats["queries"]["average_seconds"]
    st.write("Average response time:",
             f"{seconds:.2f} s" if seconds is not None else "no data yet")
    if not runs.empty:
        st.write(f"Average Recall@K across runs: {runs['recall'].mean():.3f}")
elif page == "Document Library":
    upload = st.file_uploader("Upload a PDF", type="pdf")
    if upload and st.button("Process"):
        with st.spinner("Processing..."):
            call("POST", "/documents", files={"file": (upload.name, upload.getvalue())})
        st.success("Processed")
    documents = call("GET", "/documents")
    if not documents:
        st.info("No documents yet.")
    else:
        st.dataframe(pd.DataFrame(documents), hide_index=True)
        chosen = st.selectbox("Delete a document", documents,
                              format_func=lambda d: d["name"])
        if st.button("Delete"):
            call("DELETE", f"/documents/{chosen['id']}")
            st.rerun()
elif page in ("Ask Your Documents", "Retrieval Inspector"):
    query = search_form(page)
    if query:
        asking = page == "Ask Your Documents"
        with st.spinner("Working..."):
            result = call("POST", "/ask" if asking else "/retrieve", json=query)
        if asking:
            st.text(result["answer"])
            for c in result["citations"]:
                st.caption(f"[{c['number']}] {c['document']}, page {c['page']}")
            st.subheader("Retrieved passages")
        show_passages(result["passages"])
elif page == "Evaluation Centre":
    examples = call("GET", "/dataset")
    st.write(f"{sum(e['verified'] for e in examples)} verified of {len(examples)} examples")
    with st.expander("Add an example"), st.form("example", clear_on_submit=True):
        example = {"question": st.text_input("Question"),
                   "category": st.text_input("Category", "factual"),
                   "expected_answer": st.text_input("Expected answer")}
        passage = {"document": st.text_input("Document file name"),
                   "page": int(st.number_input("Page", 1)),
                   "text": st.text_area("Exact sentence copied from that page")}
        example["verified"] = st.checkbox("I checked this against the PDF myself")
        if st.form_submit_button("Save"):
            call("POST", "/dataset", json={**example, "relevant": [passage]})
            st.success("Saved")
    with st.form("run"):
        size = st.number_input("Chunk size", 100, 4000, 800)
        overlap = st.number_input("Overlap", 0, 1000, 150)
        k = st.slider("K", 1, 50, 10)
        mode = st.selectbox("Mode", ["dense", "hybrid"])
        rerank = st.checkbox("Rerank")
        if st.form_submit_button("Run evaluation"):
            with st.spinner("Evaluating..."):
                st.json(call("POST", "/runs", json={
                    "chunk_size": int(size), "overlap": int(overlap), "k": k,
                    "mode": mode, "rerank": rerank}))
elif page == "Experiment Comparison":
    runs = runs_table()
    if runs.empty:
        st.info("No evaluation runs yet.")
    else:
        st.dataframe(runs, hide_index=True)
        runs["run"] = runs["run"].astype(str)
        st.plotly_chart(px.bar(runs, x="run", y=["recall", "mrr", "ndcg"], barmode="group"))
        st.plotly_chart(px.bar(runs, x="run", y="seconds", title="Processing time (s)"))
else:
    st.json(call("GET", "/stats"))
