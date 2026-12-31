"""Chunks of one document must not overwrite each other in the retrieval pipeline."""

import importlib
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

requests = pytest.importorskip("requests")
pytest.importorskip("dotenv")

CH3 = Path(__file__).resolve().parent.parent / "chapter3"

SECTIONS = [
    "Refunds are paid to the original card within five working days.",
    "The warranty covers the battery for twenty-four months.",
    "Express delivery adds eleven euros to every order.",
]
HANDBOOK = "\n\n".join(text + " Keep the case number." * 5 for text in SECTIONS)


def load(project, *names):
    """Import one project's modules; other tests may have left their own `config` or `tools`."""
    with patch.dict(sys.modules), patch.object(sys, "path", [str(CH3 / project), *sys.path]):
        for name in names:
            sys.modules.pop(name, None)
        return [importlib.import_module(name) for name in names]


@pytest.fixture(params=["agentic-rag", "contextual-retrieval"])
def indexed(request, tmp_path, monkeypatch):
    """Index a three-chunk handbook into the pipeline's own document store."""
    config, chunking, tools = load(request.param, "config", "chunking", "tools")
    (store_module,) = load("retrieval-pipeline", "document_store")
    store = store_module.DocumentStore()

    def post(url, json, **kwargs):
        if url.endswith("/index"):
            store.add_document(json["doc_id"], json["text"], json["metadata"])
            body = {"success": True}
        else:
            hits = [doc for doc in store.list_documents() if json["query"] in doc["text"]]
            body = {"reranked_results": [{**doc, "rerank_score": 1.0} for doc in hits]}
        return SimpleNamespace(raise_for_status=lambda: None, json=lambda: body)

    monkeypatch.setattr(requests, "post", post)

    kb = config.KnowledgeBaseConfig(
        type=config.KnowledgeBaseType.LOCAL,
        document_store_path=str(tmp_path / "document_store.json"),
    )
    path = tmp_path / "handbook.md"
    path.write_text(HANDBOOK, encoding="utf-8")
    chunking_config = config.ChunkingConfig(chunk_size=200, chunk_overlap=0)
    result = chunking.DocumentIndexer(kb, chunking_config).index_file(str(path))
    assert result["chunks_indexed"] == len(SECTIONS)
    return store, tools.KnowledgeBaseTools(kb)


def test_every_chunk_stays_in_the_index(indexed):
    store, _ = indexed
    assert store.size() == len(SECTIONS)


def test_search_finds_every_section(indexed):
    _, kb_tools = indexed
    found = [[hit["chunk_id"] for hit in kb_tools.knowledge_base_search(text)] for text in SECTIONS]
    assert found == [["handbook_chunk_0"], ["handbook_chunk_1"], ["handbook_chunk_2"]]


def test_get_document_still_returns_the_whole_document(indexed):
    _, kb_tools = indexed
    (hit,) = kb_tools.knowledge_base_search(SECTIONS[-1])
    assert hit["doc_id"] == "handbook"
    assert kb_tools.get_document(hit["doc_id"])["content"] == HANDBOOK
