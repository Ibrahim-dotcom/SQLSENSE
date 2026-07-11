import os
import requests
import numpy as np
import faiss

class VectorRetriever:
    def __init__(self, api_key: str = None, provider: str = "fallback"):
        """
        Initializes the semantic retriever.
        Args:
            api_key: The API key for Gemini or OpenAI (optional).
            provider: 'gemini', 'openai', or 'fallback'.
        """
        self.api_key = api_key
        self.provider = provider.lower() if provider else "fallback"
        self.table_names = []
        self.index = None
        self.dimension = 384  # Dimension size (falls back to 384 for sentence embeddings or tf-idf)
        
        if self.provider == "openai":
            self.dimension = 1536
        elif self.provider == "gemini":
            self.dimension = 768
            
    def _get_api_embedding(self, text: str) -> list:
        """
        Fetches embeddings from OpenAI or Gemini API using pure requests.
        """
        try:
            if self.provider == "openai":
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                }
                payload = {
                    "input": text,
                    "model": "text-embedding-3-small"
                }
                res = requests.post("https://api.openai.com/v1/embeddings", json=payload, headers=headers, timeout=10)
                if res.status_code == 200:
                    return res.json()["data"][0]["embedding"]
                else:
                    print(f"OpenAI embedding error: {res.text}")
                    
            elif self.provider == "gemini":
                headers = {
                    "Content-Type": "application/json"
                }
                payload = {
                    "model": "models/text-embedding-004",
                    "content": {
                        "parts": [{"text": text}]
                    }
                }
                url = f"https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:embedContent?key={self.api_key}"
                res = requests.post(url, json=payload, headers=headers, timeout=10)
                if res.status_code == 200:
                    return res.json()["embedding"]["values"]
                else:
                    print(f"Gemini embedding error: {res.text}")
        except Exception as e:
            print(f"Embedding API network exception: {e}")
            
        return None

    def _get_offline_embedding(self, text: str, vocabulary: list) -> list:
        """
        Generates a lightweight TF-IDF n-gram vector for offline use as a fallback.
        """
        text_lower = text.lower()
        vector = np.zeros(len(vocabulary), dtype=np.float32)
        
        # Word frequency count
        for idx, word in enumerate(vocabulary):
            if word in text_lower:
                # Give higher weight if the exact word matches
                count = text_lower.count(word)
                # Boost if word is in table/column names (represented as quoted parts like 'orders')
                boost = 2.0 if f"'{word}'" in text_lower or f" {word} " in text_lower else 1.0
                vector[idx] = count * boost
                
        # Normalize vector
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm
            
        return vector.tolist()

    def build_index(self, schema_descriptions: list):
        """
        Generates embeddings for schema descriptions and inserts them into a FAISS index.
        Args:
            schema_descriptions: List of dicts containing 'table_name' and 'description'.
        """
        self.table_names = [item["table_name"] for item in schema_descriptions]
        descriptions = [item["description"] for item in schema_descriptions]
        
        embeddings = []
        use_fallback = self.provider == "fallback" or not self.api_key
        
        if not use_fallback:
            print(f"Generating embeddings using LLM provider: {self.provider}")
            for desc in descriptions:
                vector = self._get_api_embedding(desc)
                if vector:
                    embeddings.append(vector)
                else:
                    print("API embedding failed, switching entirely to offline TF-IDF fallback.")
                    use_fallback = True
                    break
                    
        if use_fallback:
            print("Generating offline fallback TF-IDF vector index...")
            # Create a simple unique word vocabulary from descriptions, removing punctuation
            vocab_set = set()
            for desc in descriptions:
                words = desc.lower().replace("'", "").replace(",", "").replace(".", "").replace("(", "").replace(")", "").split()
                # Exclude standard noisy grammatical stop words
                stops = {"table", "contains", "columns", "primary", "key", "foreign", "referencing", "relations", "links", "to", "with", "and", "a", "an", "the", "of", "in"}
                vocab_set.update([w for w in words if len(w) > 2 and w not in stops])
                
            self.vocabulary = sorted(list(vocab_set))
            self.dimension = len(self.vocabulary) if self.vocabulary else 1
            
            if self.dimension == 1:
                # Empty schema protection
                self.vocabulary = ["dummy"]
                self.dimension = 1
                
            for desc in descriptions:
                vector = self._get_offline_embedding(desc, self.vocabulary)
                embeddings.append(vector)
                
        # Convert embeddings to numpy array
        np_embeddings = np.array(embeddings, dtype=np.float32)
        
        # Initialize FAISS Index
        self.index = faiss.IndexFlatIP(self.dimension)  # Inner Product (Cosine similarity since vectors are L2 normalized)
        self.index.add(np_embeddings)
        print(f"Successfully built FAISS Index containing {len(self.table_names)} tables (Dimension: {self.dimension})")

    def retrieve_tables(self, query: str, k: int = 3) -> list:
        """
        Given a user query, retrieves the top-k most relevant tables from FAISS.
        """
        if not self.index or not self.table_names:
            return []
            
        k = min(k, len(self.table_names))
        
        # Embed the query
        if self.provider != "fallback" and self.api_key:
            query_vector = self._get_api_embedding(query)
            if not query_vector:
                # API failure fallback
                print("Retrieval query embedding API failed. Falling back to keyword match.")
                query_vector = self._get_offline_embedding(query, self.vocabulary)
        else:
            query_vector = self._get_offline_embedding(query, self.vocabulary)
            
        np_query = np.array([query_vector], dtype=np.float32)
        
        # Query FAISS
        distances, indices = self.index.search(np_query, k)
        
        retrieved = []
        for idx in indices[0]:
            if idx != -1 and idx < len(self.table_names):
                retrieved.append(self.table_names[idx])
                
        return retrieved

# Standalone test execution
if __name__ == "__main__":
    test_schemas = [
        {"table_name": "customers", "description": "Table 'customers' contains customer_id, first_name, email, city, join_date"},
        {"table_name": "orders", "description": "Table 'orders' contains order_id, customer_id, order_date, total_amount, links customer_id to customers.customer_id"},
        {"table_name": "products", "description": "Table 'products' contains product_id, name, price, stock, category"}
    ]
    
    retriever = VectorRetriever(provider="fallback")
    retriever.build_index(test_schemas)
    
    q = "find total order amount for customers in Lagos"
    matches = retriever.retrieve_tables(q, k=2)
    print(f"Query: '{q}'")
    print(f"Top 2 Retrived tables: {matches}")
