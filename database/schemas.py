"""
database/schemas.py
Pydantic models for MongoDB documents in raw_questions and question_bank.
"""
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional, Union

from bson import ObjectId
from pydantic import BaseModel, Field


class PyObjectId(str):
    """Custom type to handle MongoDB ObjectId serialisation."""
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if isinstance(v, ObjectId):
            return str(v)
        if ObjectId.is_valid(str(v)):
            return str(v)
        raise ValueError(f"Invalid ObjectId: {v}")

    @classmethod
    def __get_pydantic_core_schema__(cls, source_type, handler):
        from pydantic_core import core_schema
        return core_schema.no_info_plain_validator_function(cls.validate)


class GenerationMetadata(BaseModel):
    model_used: str = ""
    retrieval_scores: List[float] = Field(default_factory=list)
    rerank_scores: List[float] = Field(default_factory=list)
    generation_latency_ms: int = 0


class QuestionDocument(BaseModel):
    """
    Schema for documents in the raw_questions collection.
    All generated questions land here before teacher review.
    """
    id: Optional[str] = Field(default=None, alias="_id")

    question_text: str
    type: Literal["MCQ", "descriptive"]
    options: Optional[Dict[str, str]] = None          # {"A":..,"B":..,"C":..,"D":..} for MCQ
    answer: Optional[str] = None                       # Correct option letter (MCQ)
    explanation: Optional[str] = None
    expected_answer_points: Optional[List[str]] = None
    model_answer: Optional[str] = None
    difficulty: Literal["easy", "medium", "hard"]
    bloom_level: str
    subject: str
    topic: str
    tags: List[str] = Field(default_factory=list)
    source_document: str = ""
    retrieval_chunks: List[str] = Field(default_factory=list)
    faithfulness_score: float = 1.0
    review_status: Literal["pending", "approved", "rejected"] = "pending"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    reviewed_at: Optional[datetime] = None
    generation_metadata: GenerationMetadata = Field(default_factory=GenerationMetadata)

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str, datetime: lambda v: v.isoformat()},
    }


class BankQuestionDocument(QuestionDocument):
    """
    Schema for documents in the question_bank collection (approved questions).
    Extends QuestionDocument with an approved_at timestamp.
    """
    review_status: Literal["approved"] = "approved"
    approved_at: Optional[datetime] = None


# ─────────────────────────────────────────────────────────────────────────────
# API Request / Response Models
# ─────────────────────────────────────────────────────────────────────────────

class GenerateRequest(BaseModel):
    subject: str
    topic: str
    difficulty: Literal["easy", "medium", "hard"]
    num_questions: int = Field(default=5, ge=1, le=20)
    question_type: Literal["MCQ", "descriptive", "mixed"]


class IngestResponse(BaseModel):
    status: str
    chunks_created: int
    subject_distribution: Dict[str, int]
    ingestion_time_ms: int
    warnings: List[str] = Field(default_factory=list)


class IngestTaskDocument(BaseModel):
    """
    Schema for tracking background ingestion jobs in the ingestion_tasks collection.
    """
    id: Optional[str] = Field(default=None, alias="_id")
    task_id: str
    filename: str
    status: Literal["queued", "processing", "completed", "failed"] = "queued"
    step: str = "Initialising"
    progress: int = 0
    result: Optional[IngestResponse] = None
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str, datetime: lambda v: v.isoformat()},
    }


class IngestStatusResponse(BaseModel):
    """API response for ingestion status polling."""
    task_id: str
    status: str
    step: str
    progress: int
    result: Optional[IngestResponse] = None
    error_message: Optional[str] = None


class GenerateResponse(BaseModel):
    questions: List[Dict[str, Any]]
    retrieval_metadata: Dict[str, Any]
    generation_id: str
    total_generated: int
    raw_generated: int
    validated_count: int
    total_saved: int
    dedup_rejected: int
    faithfulness_rejected: int
    validation_rejected: int
    warnings: List[str] = Field(default_factory=list)
    discarded_questions: List[Dict[str, Any]] = Field(default_factory=list)


class QuestionListResponse(BaseModel):
    questions: List[Dict[str, Any]]
    total: int
    page: int
    page_size: int
    total_pages: int


class HealthResponse(BaseModel):
    status: str
    mongodb: str
    chromadb: str
    chromadb_doc_count: int
    bm25_index: str
    embedding_model: str
    reranker_model: str
