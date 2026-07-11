import re
import requests

class SQLGenerator:
    def __init__(self, api_key: str = None, provider: str = "gemini", model: str = None):
        """
        Initializes the SQL generator with LLM adapters.
        Args:
            api_key: The LLM API key.
            provider: 'gemini', 'openai', or 'ollama'.
            model: Optional model override.
        """
        self.api_key = api_key
        self.provider = provider.lower() if provider else "gemini"
        
        # Default models
        if self.provider == "gemini":
            self.model = model or "gemini-2.0-flash"
        elif self.provider == "openai":
            self.model = model or "gpt-4o-mini"
        elif self.provider == "groq":
            self.model = model or "llama3-70b-8192"
        elif self.provider == "ollama":
            self.model = model or "llama3"
        else:
            self.model = model or "gemini-2.0-flash"

    def _build_system_prompt(self, schema_context: str, dialect: str) -> str:
        """
        Builds the prompt instructing the model to act as a precise natural-language-to-SQL translator.
        """
        return f"""You are a precise Natural Language to SQL converter for a {dialect} database.
You are given a subset of the database schema relevant to the user's question.

### DATABASE SCHEMA CONTEXT:
{schema_context}

### INSTRUCTIONS:
1. Generate an executable {dialect} SQL query that correctly answers the user's request.
2. ONLY reference tables and columns that are explicitly listed in the schema context. Do NOT hallucinate tables or columns.
3. Be highly mindful of key relationships. Use appropriate INNER JOIN, LEFT JOIN, or other join operators when querying across multiple tables.
4. ONLY write read-only statements (e.g. SELECT). Never write DROP, DELETE, ALTER, UPDATE, or INSERT queries.
5. Return ONLY the executable SQL query. Wrap the SQL query in a standard markdown SQL block:
```sql
SELECT ...
```
Do NOT add any conversational explanation, intro, or outro. Just the SQL block.
"""

    def generate_sql(self, question: str, retrieved_schemas: list, dialect: str) -> str:
        """
        Executes the LLM generation pipeline.
        Args:
            question: The user's query in English.
            retrieved_schemas: List of table descriptions retrieved via FAISS.
            dialect: The database engine dialect (sqlite, mysql, postgresql, oracle).
        """
        schema_context = "\n".join([f"- {desc}" for desc in retrieved_schemas])
        system_prompt = self._build_system_prompt(schema_context, dialect)
        
        sql_query = ""
        try:
            if self.provider == "fallback":
                # Beautiful Offline Simulation for the B.Sc. Prototype Suggestion Queries
                q_lower = question.lower()
                if "electronics" in q_lower:
                    sql_query = "SELECT product_id, name, price, stock_quantity, category FROM products WHERE category = 'Electronics' ORDER BY price;"
                elif "clothing" in q_lower or "reviews" in q_lower:
                    sql_query = "SELECT r.review_id, r.rating, r.review_text, p.name FROM reviews r JOIN products p ON r.product_id = p.product_id WHERE p.category = 'Clothing' AND r.rating = 5;"
                elif "top 3" in q_lower or "spent the most" in q_lower:
                    sql_query = "SELECT c.customer_id, c.first_name, c.last_name, SUM(p.amount) AS total_spent FROM customers c JOIN orders o ON c.customer_id = o.customer_id JOIN payments p ON o.order_id = p.order_id GROUP BY c.customer_id ORDER BY total_spent DESC LIMIT 3;"
                elif "delivered" in q_lower or "city" in q_lower:
                    sql_query = "SELECT c.city, COUNT(o.order_id) AS order_count FROM customers c JOIN orders o ON c.customer_id = o.customer_id WHERE o.shipping_status = 'Delivered' GROUP BY c.city ORDER BY order_count DESC;"
                else:
                    sql_query = "SELECT 'Offline Simulation' AS status, 'Please configure Gemini or OpenAI API key in Configurations to run custom natural queries' AS message;"
                    
            elif self.provider == "gemini":
                # Call Gemini API
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
                headers = {"Content-Type": "application/json"}
                payload = {
                    "contents": [{
                        "parts": [{"text": f"{system_prompt}\n\nUser Question: {question}\n\nGenerated SQL:"}]
                    }],
                    "generationConfig": {
                        "temperature": 0.0
                    }
                }
                res = requests.post(url, json=payload, headers=headers, timeout=15)
                if res.status_code == 200:
                    text_out = res.json()["candidates"][0]["content"]["parts"][0]["text"]
                    sql_query = self._clean_sql_block(text_out)
                else:
                    error_msg = res.text
                    try:
                        error_json = res.json()
                        if "error" in error_json and "message" in error_json["error"]:
                            error_msg = error_json["error"]["message"]
                    except:
                        pass
                        
                    if res.status_code == 429:
                        raise Exception("API Rate Limit Exceeded (429). Please wait a moment before trying again.")
                    else:
                        raise Exception(f"Gemini API Error {res.status_code}: {error_msg}")
                    
            elif self.provider == "openai":
                # Call OpenAI Chat API
                url = "https://api.openai.com/v1/chat/completions"
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                }
                payload = {
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": question}
                    ],
                    "temperature": 0.0
                }
                res = requests.post(url, json=payload, headers=headers, timeout=15)
                if res.status_code == 200:
                    text_out = res.json()["choices"][0]["message"]["content"]
                    sql_query = self._clean_sql_block(text_out)
                else:
                    error_msg = res.text
                    try:
                        error_json = res.json()
                        if "error" in error_json and "message" in error_json["error"]:
                            error_msg = error_json["error"]["message"]
                    except:
                        pass
                        
                    if res.status_code == 429:
                        raise Exception("API Rate Limit Exceeded (429). Please wait a moment before trying again.")
                    else:
                        raise Exception(f"OpenAI API Error {res.status_code}: {error_msg}")
                        
            elif self.provider == "groq":
                # Call Groq API (OpenAI compatible)
                url = "https://api.groq.com/openai/v1/chat/completions"
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                }
                payload = {
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": question}
                    ],
                    "temperature": 0.0
                }
                res = requests.post(url, json=payload, headers=headers, timeout=15)
                if res.status_code == 200:
                    text_out = res.json()["choices"][0]["message"]["content"]
                    sql_query = self._clean_sql_block(text_out)
                else:
                    error_msg = res.text
                    try:
                        error_json = res.json()
                        if "error" in error_json and "message" in error_json["error"]:
                            error_msg = error_json["error"]["message"]
                    except:
                        pass
                        
                    if res.status_code == 429:
                        raise Exception("Groq Rate Limit Exceeded (429). Please wait a moment before trying again.")
                    else:
                        raise Exception(f"Groq API Error {res.status_code}: {error_msg}")
                    
            elif self.provider == "ollama":
                # Call local Ollama API
                url = "http://localhost:11434/api/generate"
                payload = {
                    "model": self.model,
                    "prompt": f"{system_prompt}\n\nUser Question: {question}\n\nGenerated SQL:",
                    "stream": False,
                    "options": {
                        "temperature": 0.0
                    }
                }
                res = requests.post(url, json=payload, timeout=20)
                if res.status_code == 200:
                    text_out = res.json()["response"]
                    sql_query = self._clean_sql_block(text_out)
                else:
                    raise Exception(f"Ollama API returned status {res.status_code}: {res.text}")
                    
        except Exception as e:
            print(f"SQL Generation error: {e}")
            # Mock / sandbox dummy output if completely offline or missing key to avoid hard crash
            sql_query = f"-- [ERROR: LLM generation failed: {str(e)}]\nSELECT 'Error in generation pipeline' AS status;"
            
        return sql_query

    def _clean_sql_block(self, text: str) -> str:
        """
        Parses the markdown code blocks out of the LLM response to get a clean query.
        """
        pattern = r"```sql\s*(.*?)\s*```"
        match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
            
        # Fallback to general markdown block
        pattern_gen = r"```\s*(.*?)\s*```"
        match_gen = re.search(pattern_gen, text, re.DOTALL)
        if match_gen:
            return match_gen.group(1).strip()
            
        return text.strip()
