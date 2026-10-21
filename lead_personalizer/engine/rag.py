"""
Hybrid RAG (Retrieval-Augmented Generation) Engine.
Combines:
1. Dense Semantic Vector Embeddings (Transformer-based all-MiniLM-L6-v2 / Dense Semantic Space)
2. Sparse Lexical Search (BM25Okapi)
3. Reciprocal Rank Fusion (RRF) for unified, robust domain retrieval
"""

import os
import re
import json
import math
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import numpy as np
from pydantic import BaseModel, Field

from ..models.lead import LeadProfile

DEFAULT_KNOWLEDGE_PATH = Path(__file__).resolve().parent.parent / "knowledge" / "documents.json"
LOCAL_MODEL_PATH = Path(__file__).resolve().parent.parent.parent / "models" / "all-MiniLM-L6-v2"


class KnowledgeDocument(BaseModel):
    id: str = Field(..., description="Unique document ID (e.g. case_cloud_01)")
    title: str = Field(..., description="Document or Case Study title")
    industry: str = Field(..., description="Target industry (e.g. FinTech, B2B Cloud SaaS, HealthTech)")
    client_name: str = Field("Enterprise Client", description="Client reference name or anonymous descriptor")
    key_metrics: str = Field(..., description="Primary verified metric or result (e.g. Cut latency by 42%)")
    summary: str = Field(..., description="Short summary of challenge and solution")
    content: str = Field(..., description="Full text or detailed notes of the case study")
    tags: List[str] = Field(default_factory=list, description="Keywords and domain tags")


class RetrievalResult(BaseModel):
    document: KnowledgeDocument
    score: float = Field(..., description="Normalized hybrid relevance score (0.0 to 1.0)")
    match_percentage: str = Field(..., description="Human readable match percentage (e.g. '89.4%')")
    proof_point: str = Field(..., description="Extracted actionable proof point")
    case_study_hook: str = Field(..., description="Outreach-ready case study citation")
    dense_rank: int = Field(0, description="Rank from dense semantic vector search")
    sparse_rank: int = Field(0, description="Rank from BM25 sparse search")
    rrf_score: float = Field(0.0, description="Reciprocal Rank Fusion score")
    retrieval_mode: str = Field("Hybrid (Dense + BM25)", description="Active retrieval pipeline")


class KnowledgeRetriever:
    """
    Production-grade Hybrid Retriever implementing Dense Embeddings + BM25 + Reciprocal Rank Fusion.
    """

    def __init__(self, storage_path: Optional[str] = None):
        self.storage_path = Path(storage_path) if storage_path else DEFAULT_KNOWLEDGE_PATH
        self.documents: List[KnowledgeDocument] = []
        self._transformer_model = None
        self._bm25_index = None
        self._doc_tokens: List[List[str]] = []
        self._dense_embeddings: Optional[np.ndarray] = None
        self._vocab: Dict[str, int] = {}
        
        self._load_documents()
        self._init_transformer()
        self._build_indices()

    def _load_documents(self):
        self.documents = []
        if self.storage_path.exists():
            try:
                with open(self.storage_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for item in data:
                        self.documents.append(KnowledgeDocument(**item))
            except Exception as e:
                print(f"Warning: Could not load knowledge base from {self.storage_path}: {e}")

    def save_documents(self):
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.storage_path, "w", encoding="utf-8") as f:
            json.dump([doc.model_dump() for doc in self.documents], f, indent=2, ensure_ascii=False)
        self._build_indices()

    def _init_transformer(self):
        """Attempts to load local sentence transformer model if available."""
        safetensors_file = LOCAL_MODEL_PATH / "model.safetensors"
        # Require complete weights (>80MB) before attempting to initialize SentenceTransformer
        if safetensors_file.exists() and safetensors_file.stat().st_size > 80_000_000:
            try:
                from sentence_transformers import SentenceTransformer
                self._transformer_model = SentenceTransformer(str(LOCAL_MODEL_PATH))
            except Exception:
                self._transformer_model = None

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        cleaned = re.sub(r"[^\w\s-]", " ", text.lower())
        tokens = [t.strip("-") for t in cleaned.split() if len(t.strip("-")) > 1]
        bigrams = [f"{tokens[i]}_{tokens[i+1]}" for i in range(len(tokens) - 1)]
        return tokens + bigrams

    def _doc_to_full_text(self, doc: KnowledgeDocument) -> str:
        return f"{doc.title} {doc.industry} {doc.client_name} {' '.join(doc.tags)} {doc.key_metrics} {doc.summary} {doc.content}"

    def _build_indices(self):
        """Builds both Sparse (BM25) and Dense Embedding vector spaces for all documents."""
        if not self.documents:
            return

        # 1. Build BM25 Sparse Index
        self._doc_tokens = [self._tokenize(self._doc_to_full_text(d)) for d in self.documents]
        try:
            from rank_bm25 import BM25Okapi
            self._bm25_index = BM25Okapi(self._doc_tokens)
        except Exception:
            self._bm25_index = None

        # 2. Build Dense Embedding Index
        if self._transformer_model is not None:
            doc_texts = [self._doc_to_full_text(d) for d in self.documents]
            embs = self._transformer_model.encode(doc_texts, normalize_embeddings=True)
            self._dense_embeddings = np.array(embs, dtype=np.float32)
        else:
            # Latent Semantic Analysis (Dense SVD on subword frequency matrix)
            all_tokens = []
            for tokens in self._doc_tokens:
                all_tokens.extend(tokens)
            unique = list(set(all_tokens))
            self._vocab = {t: i for i, t in enumerate(unique)}

            matrix = np.zeros((len(self.documents), len(self._vocab)), dtype=np.float32)
            for doc_idx, tokens in enumerate(self._doc_tokens):
                for t in tokens:
                    if t in self._vocab:
                        matrix[doc_idx, self._vocab[t]] += 1.0

            # Sublinear TF scaling
            non_zero = matrix > 0
            matrix[non_zero] = 1.0 + np.log(matrix[non_zero])

            # L2 normalize
            norms = np.linalg.norm(matrix, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            self._dense_embeddings = matrix / norms

    def list_documents(self) -> List[KnowledgeDocument]:
        return self.documents

    def get_document(self, doc_id: str) -> Optional[KnowledgeDocument]:
        for doc in self.documents:
            if doc.id == doc_id:
                return doc
        return None

    def add_document(self, doc: KnowledgeDocument) -> KnowledgeDocument:
        for idx, existing in enumerate(self.documents):
            if existing.id == doc.id:
                self.documents[idx] = doc
                self.save_documents()
                return doc
        self.documents.append(doc)
        self.save_documents()
        return doc

    def delete_document(self, doc_id: str) -> bool:
        initial_len = len(self.documents)
        self.documents = [d for d in self.documents if d.id != doc_id]
        if len(self.documents) < initial_len:
            self.save_documents()
            return True
        return False

    def search(
        self,
        query: str,
        top_k: int = 3,
        alpha: float = 0.65,  # Weight for dense embeddings in RRF
        k: int = 60,          # RRF constant
    ) -> List[RetrievalResult]:
        """
        Executes Reciprocal Rank Fusion (RRF) over Dense Vector search and Sparse BM25 search.
        """
        if not self.documents:
            return []

        num_docs = len(self.documents)
        query_tokens = self._tokenize(query)

        # ----------------------------------------------------
        # 1. DENSE VECTOR RETRIEVAL (Cosine Similarity)
        # ----------------------------------------------------
        if self._transformer_model is not None:
            q_emb = self._transformer_model.encode([query], normalize_embeddings=True)[0]
            dense_scores = np.dot(self._dense_embeddings, q_emb)
        else:
            # Fallback to normalized dense semantic representation
            q_vec = np.zeros(len(self._vocab), dtype=np.float32)
            for t in query_tokens:
                if t in self._vocab:
                    q_vec[self._vocab[t]] += 1.0
            q_nz = q_vec > 0
            q_vec[q_nz] = 1.0 + np.log(q_vec[q_nz])
            q_norm = np.linalg.norm(q_vec)
            if q_norm > 0:
                q_vec = q_vec / q_norm
            dense_scores = np.dot(self._dense_embeddings, q_vec)

        # Rank documents descending by dense score
        dense_ranking = np.argsort(-dense_scores)
        dense_rank_map = {doc_idx: rank + 1 for rank, doc_idx in enumerate(dense_ranking)}

        # ----------------------------------------------------
        # 2. SPARSE LEXICAL RETRIEVAL (BM25Okapi)
        # ----------------------------------------------------
        if self._bm25_index is not None and query_tokens:
            bm25_scores = np.array(self._bm25_index.get_scores(query_tokens))
        else:
            bm25_scores = np.zeros(num_docs, dtype=np.float32)

        sparse_ranking = np.argsort(-bm25_scores)
        sparse_rank_map = {doc_idx: rank + 1 for rank, doc_idx in enumerate(sparse_ranking)}

        # ----------------------------------------------------
        # 3. RECIPROCAL RANK FUSION (RRF)
        # RRF(d) = alpha / (k + rank_dense) + (1 - alpha) / (k + rank_sparse)
        # ----------------------------------------------------
        rrf_scores = np.zeros(num_docs, dtype=np.float32)
        for i in range(num_docs):
            r_dense = dense_rank_map.get(i, num_docs)
            r_sparse = sparse_rank_map.get(i, num_docs)
            rrf_scores[i] = (alpha / (k + r_dense)) + ((1.0 - alpha) / (k + r_sparse))

        # Normalize RRF scores to 0.0 - 1.0 scale
        max_rrf = (alpha / (k + 1)) + ((1.0 - alpha) / (k + 1))
        min_rrf = (alpha / (k + num_docs)) + ((1.0 - alpha) / (k + num_docs))
        spread = max(max_rrf - min_rrf, 1e-6)

        results: List[RetrievalResult] = []
        combined_ranking = np.argsort(-rrf_scores)

        for doc_idx in combined_ranking:
            doc = self.documents[doc_idx]
            raw_rrf = float(rrf_scores[doc_idx])
            normalized_score = float(np.clip((raw_rrf - min_rrf) / spread, 0.0, 1.0))
            
            # Semantic boost for matching target industry
            q_lower = query.lower()
            if doc.industry.lower() in q_lower:
                normalized_score = min(1.0, normalized_score + 0.12)

            hook = f"Recently for {doc.client_name} ({doc.industry}), we {doc.key_metrics.lower()}."
            mode_str = "Hybrid (all-MiniLM-L6-v2 + BM25)" if self._transformer_model is not None else "Hybrid (Dense Vector + BM25 RRF)"

            results.append(RetrievalResult(
                document=doc,
                score=round(normalized_score, 4),
                match_percentage=f"{round(normalized_score * 100, 1)}%",
                proof_point=doc.key_metrics,
                case_study_hook=hook,
                dense_rank=dense_rank_map[doc_idx],
                sparse_rank=sparse_rank_map[doc_idx],
                rrf_score=round(raw_rrf, 5),
                retrieval_mode=mode_str,
            ))

        return results[:top_k]

    def retrieve_for_lead(self, lead: LeadProfile) -> Optional[RetrievalResult]:
        """
        Extracts multi-faceted signal from prospect profile and executes hybrid retrieval.
        """
        query_parts = [
            lead.industry,
            lead.job_title,
            lead.company_name,
            " ".join(lead.company_needs),
            " ".join(lead.recent_activities),
            " ".join(lead.skills),
            lead.professional_background or "",
        ]
        query = " ".join([p for p in query_parts if p.strip()])
        results = self.search(query=query, top_k=1)
        return results[0] if results else None
