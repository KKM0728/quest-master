import json
import threading

from search_flow import build_search_graph
from pathlib import Path

from langchain_core.tools import tool
from langchain_chroma import Chroma
from langchain_community.cross_encoders import HuggingFaceCrossEncoder
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.retrievers import BM25Retriever
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

DOCUMENTS = Path(__file__).resolve().parent / "documents"
EMBEDDING_MODEL = "text-embedding-3-small"
RERANK_MODEL = "BAAI/bge-reranker-v2-m3"


def load_chunks(directory=DOCUMENTS):
    """PDF 페이지를 청크로 나누고 출처·페이지·청크 ID를 붙인다."""
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=80)
    chunks = []
    for path in sorted(Path(directory).glob("*.pdf")):
        for page_number, page in enumerate(PyPDFLoader(str(path)).load(), start=1):
            for number, chunk in enumerate(splitter.split_documents([page]), start=1):
                chunk.metadata = {
                    "source": path.name,
                    "page": page_number,
                    "chunk_id": f"{path.name}:p{page_number}:c{number}",
                }
                chunks.append(chunk)
    return chunks


def build_index(directory=DOCUMENTS, embeddings=None):
    chunks = load_chunks(directory)
    ids = [doc.metadata["chunk_id"] for doc in chunks]
    vector = Chroma.from_documents(
        chunks, embedding=embeddings if embeddings is not None else OpenAIEmbeddings(model=EMBEDDING_MODEL),
        ids=ids, collection_name="course_v2",
    )
    keyword = BM25Retriever.from_documents(chunks, k=min(6, len(chunks)))
    return vector.as_retriever(search_kwargs={"k": min(6, len(chunks))}), keyword


def hybrid_search(query, vector, keyword):
    """두 순위를 역순위 점수로 합치고 청크 ID 기준 중복을 제거한다."""
    scores, documents = {}, {}
    for retriever in (vector, keyword):
        for rank, doc in enumerate(retriever.invoke(query), start=1):
            chunk_id = doc.metadata["chunk_id"]
            documents[chunk_id] = doc
            # 60은 RRF에서 흔히 쓰는 상수로, 1등과 2등의 점수 차이를 완만하게 만든다.
            scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (60 + rank)
    ranked_ids = sorted(scores, key=scores.get, reverse=True)
    return [documents[chunk_id] for chunk_id in ranked_ids]


def rerank(query, candidates, ranker, limit=3):
    """Cross-Encoder 점수로 재정렬하고 근거와 출처를 반환한다."""
    if not candidates:
        return []
    scores = ranker.score([(query, doc.page_content) for doc in candidates])
    ranked = sorted(zip(scores, candidates), key=lambda pair: pair[0], reverse=True)
    return [
        {"text": doc.page_content, "source": doc.metadata["source"], "page": doc.metadata["page"]}
        for _, doc in ranked[:limit]
    ]



def build_search_tool(review, directory=DOCUMENTS):
    @tool
    def search_documents(query: str) -> str:
        """프로젝트 PDF에서 정책, 규정, 공략 등의 근거와 페이지를 검색한다."""
        nonlocal index, ranker
        with lock:  # 병렬 첫 검색이 인덱스를 동시에 만들지 않도록 한다.
            if index is None:
                index = build_index(directory)
            if ranker is None:
                ranker = HuggingFaceCrossEncoder(
                    model_name=RERANK_MODEL, model_kwargs={"device": "cpu"}
                )
        vector, keyword = index

        def retrieve(question):
            return rerank(question, hybrid_search(question, vector, keyword), ranker)

        graph = build_search_graph(retrieve, review)
        state = graph.invoke({"original": query, "query": query, "rewrites": 0})
        return json.dumps(state["result"], ensure_ascii=False)

    index = ranker = None
    lock = threading.Lock()
    return search_documents
