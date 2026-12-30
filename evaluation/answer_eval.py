"""Faithfulness and answer relevance scored by your local LLM.
This is a simple custom judge, not Ragas. Spot-check its scores by hand."""
import re

from backend import config
from backend.services.rag_service import answer_question, ask_ollama


def judge(instruction: str, generate) -> float | None:
    reply = generate(instruction + "\nReply with only a number from 0 to 10.")
    match = re.fullmatch(r"\s*(10|\d)(\s*/\s*10)?\.?\s*", reply)
    return int(match.group(1)) / 10 if match else None  # None = unusable reply


def score_answer(question: str, passages: list[dict], generate=None) -> dict:
    generate = generate or (lambda p: ask_ollama(p, config.OLLAMA_URL, config.OLLAMA_MODEL))
    answer = answer_question(question, passages, generate)["answer"]
    context = "\n".join(p["text"] for p in passages)
    return {
        "answer": answer,
        "faithfulness": judge(f"How well is every claim in the ANSWER supported by the "
                              f"CONTEXT?\nCONTEXT: {context}\nANSWER: {answer}", generate),
        "relevance": judge(f"How directly does the ANSWER address the QUESTION?\n"
                           f"QUESTION: {question}\nANSWER: {answer}", generate),
    }
