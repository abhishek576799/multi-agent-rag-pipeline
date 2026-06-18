# Multi-Agent RAG Pipeline (Rule-Based Orchestration)

## Overview
Enterprise-grade RAG pipeline with:
- Rule-based agents (router, retrieval, tool, validator)
- Hybrid search (vector + keyword)
- Reranking (cross-encoder / LLM)
- Governance layer (PII, prompt injection)
- Evaluation metrics

## Architecture

User → Router → Retrieval → Tool → Synthesizer → Validator

## Tech Stack
- Azure AI Search
- Azure OpenAI (Foundry)
- FastAPI
- Python

## How to run

```bash
pip install -r requirements.txt
uvicorn main:app --reload
