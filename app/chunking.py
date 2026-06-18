import re
from typing import List, Dict
from app import config


def fixed_chunk_text(text: str) -> List[str]:
    words = text.split()          #split text into words
    if not words:
        return []

    chunks = []
    step = max(1, config.FIXED_CHUNK_SIZE - config.FIXED_CHUNK_OVERLAP)

    for i in range(0, len(words), step):
        chunk_words = words[i:i + config.FIXED_CHUNK_SIZE]
        if chunk_words:
            chunks.append(" ".join(chunk_words)) #joinig words back to sentences based on how many words are mentioned in chunk size

    return chunks


def split_into_sections(text: str) -> List[Dict[str, str]]:  # this is semantic enrichment layer
    lines = text.splitlines()
    sections = []
    current_title = "Introduction"
    current_buffer = []

    heading_pattern = re.compile(r"^(#{1,6}\s+.+|\d+(\.\d+)*\s+.+|[A-Z][A-Z\s\-]{3,})$")

    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            continue

        if heading_pattern.match(line_stripped):
            if current_buffer:
                sections.append({
                    "section_title": current_title,
                    "text": "\n".join(current_buffer)
                })
            current_title = line_stripped
            current_buffer = []
        else:
            current_buffer.append(line_stripped)

    if current_buffer:
        sections.append({
            "section_title": current_title,
            "text": "\n".join(current_buffer)
        })

    return sections


def semantic_section_aware_chunk_text(text: str) -> List[Dict[str, str]]: #This is the core of your advanced RAG
    sections = split_into_sections(text)   #It breasks documents into logical sections
    output = []

    for section in sections:
        chunks = fixed_chunk_text(
            section["text"],
            config.FIXED_CHUNK_SIZE,
            config.FIXED_CHUNK_OVERLAP
        )

        for c in chunks:
            output.append({
                "section_title": section["section_title"],
                "content": c
            })

    return output


def chunk_document(text: str) -> List[Dict[str, str]]:
    if config.CHUNK_MODE == "semantic_section_aware":
        return semantic_section_aware_chunk_text(text)

    return [
        {"section_title": "Unknown", "content": c}
        for c in fixed_chunk_text(
            text,
            config.FIXED_CHUNK_SIZE,
            config.FIXED_CHUNK_OVERLAP
        )
    ]