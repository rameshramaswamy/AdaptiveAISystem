from qdrant_client import QdrantClient, models
from fastembed import TextEmbedding
from flashrank import Ranker, RerankRequest 
from ..core.config import settings
import uuid

class SemanticMemory:
    def __init__(self):
        # Initialize Qdrant Client
        self.client = QdrantClient(url=settings.QDRANT_URL)
        self.collection_name = "episodic_memory"
        
        # Initialize fast local embedding model (runs on CPU)
        self.embedding_model = TextEmbedding(model_name=settings.EMBEDDING_MODEL_NAME)
        self.reranker = Ranker(model_name="ms-marco-TinyBERT-L-2-v2-onnx", cache_dir="/tmp")
        # Ensure collection exists on startup
        self.sparse_model = TextEmbedding(model_name="prithivida/Splade_pp_en_v1") 
        self._ensure_collection()

    def _ensure_collection(self):
        try:
            self.client.get_collection(self.collection_name)
        except Exception:
            # Create collection if it doesn't exist
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=384,  # Size for bge-small-en-v1.5
                    distance=models.Distance.COSINE,
                    
                ),
                sparse_vectors_config={
                    "sparse": models.SparseVectorParams(index=models.SparseIndexParams(on_disk=True))
                }
                # OPTIMIZATION 1: HNSW Index Configuration
                # Defines how the graph is built. 
                # m=16: Edges per node (higher = better recall, slower build)
                # ef_construct=100: Search depth during build
                hnsw_config=models.HnswConfigDiff(
                    m=16,
                    ef_construct=100,
                    full_scan_threshold=10000 # Only use HNSW if >10k items
                ),
                # OPTIMIZATION 2: Scalar Quantization (Compression)
                # Converts 32-bit floats to 8-bit integers. 
                # Reduces RAM by ~4x with <1% accuracy loss.
                quantization_config=models.ScalarQuantization(
                    scalar=models.ScalarQuantizationConfig(
                        type=models.ScalarType.INT8,
                        quantile=0.99,
                        always_ram=True
                    )
                )
            )

    def _vectorize(self, text: str):
        # fastembed returns a generator, we take the first item
        return list(self.embedding_model.embed([text]))[0]
    
    def _get_sparse_vector(self, text: str):
        # Generate generic sparse vector
        # Note: fastembed syntax might vary slightly per version, verify docs
        return list(self.sparse_model.embed([text]))[0]
    
    async def save_memory(self, user_id: str, text: str, role: str, arousal: float = 0.5):
        """
        Stores a memory with an 'emotional weight'.
        """
        dense_vec = self._vectorize(text)
        sparse_vec = self._get_sparse_vector(text)
        point = models.PointStruct(
            id=str(uuid.uuid4()),
            vector={

                "dense": dense_vec,
                "sparse": sparse_vec.indices.tolist(),
            },
            payload={
                "user_id": user_id,
                "text": text,
                "role": role,
                "arousal_weight": arousal,  # The "Innovation": Emotional Weight
                "timestamp": 0 # TODO: Add real timestamp
            }
        )
        
        self.client.upsert(
            collection_name=self.collection_name,
            points=[point]
        )

    async def search_relevant(self, user_id: str, query: str, limit: int = 3):
        """
        Retrieves context using Retrieve-Then-Rerank pipeline.
        """
        query_vector = self._vectorize(query)
        
        # 1. Broad Retrieval: Fetch top 10 candidates (more than we need)
        hits = self.client.search(
            collection_name=self.collection_name,
            query_vector=models.NamedVector(
                name="dense", 
                vector=self._vectorize(query)
            ),
            # In production, you would add the query_sparse_vector here too
            limit=10
        )
        
        if not hits:
            return []

        # 2. Re-Ranking: Grade them for actual relevance
        passages = [
            {"id": hit.id, "text": hit.payload["text"], "meta": hit.payload} 
            for hit in hits
        ]
        
        rerank_request = RerankRequest(query=query, passages=passages)
        results = self.reranker.rank(rerank_request)
        
        # 3. Return Top K high-quality results
        # We only return results that have a score > 0.5 (noise filter)
        return [res["text"] for res in results[:limit] if res["score"] > 0.5]