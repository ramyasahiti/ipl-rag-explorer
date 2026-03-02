# IPL RAG Explorer

## Leveraging Retrieval-Augmented Generation (RAG) for Scalable Exploration of IPL Cricket Data

---

## Overview

IPL RAG Explorer is an end-to-end AI-powered system that enables natural language querying of structured IPL cricket data.

Users can ask questions like:

- "Who scored the most runs in IPL 2021?"
- "Players who scored 50 and took 2 wickets in the same match"
- "Top 10 bowlers with lowest economy rate (min 1000 balls)"

The system dynamically converts natural language into optimized SQL queries using an LLM-powered text-to-SQL pipeline and returns structured, data-backed responses.

---

## Key Features

- LLM-driven Text-to-SQL generation using LangChain + OpenAI
- Schema-aware SQL query construction
- Multi-condition match-level filtering (joins across batting & bowling stats)
- Fuzzy player-name normalization using RapidFuzz
- Fallback reasoning using LLM + Wikipedia
- Interactive Streamlit UI
- Latency tracking & feedback logging
- Fully Dockerized for one-command deployment
- Secure API key handling via environment variables

---

## Tech Stack

### Languages
- Python
- SQL

### AI/LLM Stack
- LangChain
- OpenAI GPT-4
- Retrieval-Augmented Generation (RAG)

### Data Layer
- SQLite (structured IPL ball-by-ball dataset)

### Frontend
- Streamlit

### Deployment
- Docker
- Docker Hub

---

## Architecture

User Query → Preprocessing & Name Normalization → Schema-aware Prompt Template → LLM Generates SQL → SQLite Execution → Structured Answer Generation → Streamlit UI  

Fallback Path: If SQL fails → LLM Reasoning → Wikipedia Summary

---

## Docker Deployment

### Pull from Docker Hub
docker pull 245622733069/rag-ipl

### Run with API key
docker run -p 8501:8501 -e OPENAI_API_KEY=your_key_here 245622733069/rag-ipl

Then visit:
http://localhost:8501



