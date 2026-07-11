import os
import traceback
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

# Import our modular intelligence and execution components
from .schema_analyzer import SchemaAnalyzer
from .vector_retriever import VectorRetriever
from .sql_generator import SQLGenerator
from .sql_validator import SQLValidator
from .sql_executor import SQLExecutor

# Global in-memory cache to simulate sessions for the B.Sc. Prototype demo
# In production, this would be backed by Redis or database session layers.
ACTIVE_SESSION = {
    "connection_url": None,
    "dialect": "sqlite",
    "analyzer": None,
    "retriever": None,
    "executor": None,
    "schema_metadata": None,
    "descriptions": None,
    "api_key": None,
    "provider": "fallback"
}

def _build_connection_url(data: dict):
    """
    Builds a SQLAlchemy connection URL from user-friendly individual fields.
    Accepts: db_type, file_path (SQLite), host, port, database, username, password.
    Falls back to raw connection_url for backward compatibility.
    If nothing is provided, defaults to the demo SQLite database.
    """
    # Backward-compat: raw URL provided directly
    if data.get("connection_url"):
        url = data["connection_url"]
        url_lower = url.lower()
        if "postgresql" in url_lower or "postgres" in url_lower:
            return url, "postgresql"
        elif "mysql" in url_lower:
            return url, "mysql"
        elif "oracle" in url_lower:
            return url, "oracle"
        return url, "sqlite"

    db_type = (data.get("db_type") or "sqlite").lower()

    if db_type == "sqlite":
        file_path = (data.get("file_path") or "").strip()
        if not file_path:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            file_path = os.path.abspath(os.path.join(base_dir, "..", "demo_data", "sqlsense_demo.db"))
        return f"sqlite:///{file_path}", "sqlite"

    # Server-based databases
    host     = data.get("host", "localhost")
    port     = data.get("port", 5432 if db_type == "postgresql" else 3306 if db_type == "mysql" else 1521)
    database = data.get("database", "")
    username = data.get("username", "")
    password = data.get("password", "")

    if db_type in ("postgresql", "postgres"):
        return f"postgresql+psycopg2://{username}:{password}@{host}:{port}/{database}", "postgresql"
    elif db_type == "mysql":
        return f"mysql+pymysql://{username}:{password}@{host}:{port}/{database}", "mysql"
    elif db_type == "oracle":
        return f"oracle+cx_oracle://{username}:{password}@{host}:{port}/?service_name={database}", "oracle"

    raise ValueError(f"Unsupported database type: '{db_type}'. Use sqlite, postgresql, mysql, or oracle.")


@api_view(['POST'])
def connect_database(request):
    """
    POST API to connect to a target database, extract schema, and build the FAISS index.
    Accepts individual friendly fields OR a raw connection_url.
    Individual fields: db_type, file_path (SQLite) | host, port, database, username, password (server DBs)
    Also accepts: provider (gemini|openai|ollama|fallback), api_key
    """
    try:
        data = request.data
        provider = data.get("provider", "fallback")
        api_key = data.get("api_key", None)

        # Build connection URL from individual fields
        try:
            conn_url, dialect = _build_connection_url(data)
        except ValueError as ve:
            return Response({"success": False, "error": str(ve)}, status=status.HTTP_400_BAD_REQUEST)

        print(f"Connecting to database: {conn_url} (Embeddings: {provider})")

        # 1. Connect and analyze schema metadata
        analyzer = SchemaAnalyzer(conn_url)
        metadata = analyzer.extract_schema()
        descriptions = analyzer.generate_descriptions(metadata)
        
        # 2. Build the FAISS semantic retriever index
        retriever = VectorRetriever(api_key=api_key, provider=provider)
        retriever.build_index(descriptions)
        
        # 3. Create the sandboxed sql executor
        executor = SQLExecutor(conn_url)
        
        # 4. Save to global session cache
        ACTIVE_SESSION["connection_url"] = conn_url
        ACTIVE_SESSION["dialect"] = dialect
        ACTIVE_SESSION["analyzer"] = analyzer
        ACTIVE_SESSION["retriever"] = retriever
        ACTIVE_SESSION["executor"] = executor
        ACTIVE_SESSION["schema_metadata"] = metadata
        ACTIVE_SESSION["descriptions"] = descriptions
        ACTIVE_SESSION["api_key"] = api_key
        ACTIVE_SESSION["provider"] = provider
        
        return Response({
            "success": True,
            "message": "Database connected and semantically indexed successfully!",
            "connection_url": conn_url,
            "dialect": dialect,
            "tables": list(metadata.keys()),
            "schema_details": metadata
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        print(traceback.format_exc())
        return Response({
            "success": False,
            "error": f"Connection/Indexing failed: {str(e)}"
        }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
def execute_natural_query(request):
    """
    POST API to query the connected database in English.
    Translates, validates with correction loops, executes in read-only sandbox, and returns results.
    Expects JSON:
    {
        "question": "Show all reviews for products in the Clothing category with rating 5",
        "provider": "gemini" | "openai" | "ollama", (optional, overrides connection provider)
        "api_key": "YOUR_LLM_API_KEY", (optional, overrides connection key)
        "model": "gemini-1.5-flash", (optional)
        "max_attempts": 3 (optional, default 3)
    }
    """
    try:
        # Check active session
        if not ACTIVE_SESSION["connection_url"] or not ACTIVE_SESSION["retriever"]:
            # Auto-connect to mock DB if no active session exists
            # This makes the API extremely user-friendly and robust!
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            mock_db_path = os.path.abspath(os.path.join(base_dir, "..", "demo_data", "sqlsense_demo.db"))
            conn_url = f"sqlite:///{mock_db_path}"
            
            analyzer = SchemaAnalyzer(conn_url)
            metadata = analyzer.extract_schema()
            descriptions = analyzer.generate_descriptions(metadata)
            retriever = VectorRetriever(provider="fallback")
            retriever.build_index(descriptions)
            executor = SQLExecutor(conn_url)
            
            ACTIVE_SESSION["connection_url"] = conn_url
            ACTIVE_SESSION["dialect"] = "sqlite"
            ACTIVE_SESSION["analyzer"] = analyzer
            ACTIVE_SESSION["retriever"] = retriever
            ACTIVE_SESSION["executor"] = executor
            ACTIVE_SESSION["schema_metadata"] = metadata
            ACTIVE_SESSION["descriptions"] = descriptions
            ACTIVE_SESSION["provider"] = "fallback"
            
        data = request.data
        question = data.get("question")
        
        if not question:
            return Response({
                "success": False,
                "error": "Query field 'question' is required."
            }, status=status.HTTP_400_BAD_REQUEST)
            
        # Extract optional API overrides
        provider = data.get("provider", ACTIVE_SESSION["provider"])
        api_key = data.get("api_key", ACTIVE_SESSION["api_key"])
        model = data.get("model", None)
        max_attempts = int(data.get("max_attempts", 3))
        
        dialect = ACTIVE_SESSION["dialect"]
        retriever = ACTIVE_SESSION["retriever"]
        executor = ACTIVE_SESSION["executor"]
        descriptions = ACTIVE_SESSION["descriptions"]
        
        # 1. RETRIEVE relevant schemas using FAISS (Retrieve top-2 tables to prevent bloated prompt context)
        retrieved_table_names = retriever.retrieve_tables(question, k=2)
        
        # Fallback to general schema if retrieval returns empty
        if not retrieved_table_names:
            retrieved_table_names = list(ACTIVE_SESSION["schema_metadata"].keys())[:2]
            
        retrieved_descriptions = [
            desc["description"] for desc in descriptions if desc["table_name"] in retrieved_table_names
        ]
        
        # 2. GENERATE AND VALIDATE QUERY WITH SELF-CORRECTION LOOP
        generator = SQLGenerator(api_key=api_key, provider=provider, model=model)
        validator = SQLValidator(target_dialect=dialect)
        
        current_question = question
        generation_attempts = []
        final_sql = ""
        is_valid = False
        validation_error = None
        
        for attempt in range(1, max_attempts + 1):
            print(f"SQLSense translation attempt {attempt} of {max_attempts}...")
            
            # Generate SQL
            generated_sql = generator.generate_sql(current_question, retrieved_descriptions, dialect)
            
            # Validate SQL
            val_result = validator.validate_sql(generated_sql)
            is_valid = val_result["valid"]
            validation_error = val_result["error"]
            
            attempt_log = {
                "attempt": attempt,
                "generated_sql": generated_sql,
                "valid": is_valid,
                "error": validation_error
            }
            generation_attempts.append(attempt_log)
            
            if is_valid:
                final_sql = generated_sql
                break
                
            # If invalid, prepare feedback prompt for correction in next loop iteration
            print(f"Validation failed: {validation_error}. Retrying with feedback.")
            current_question = validator.get_correction_prompt(generated_sql, validation_error)
            
        # 3. TRANSPILE SQL DIALECT
        if is_valid and final_sql:
            final_sql = validator.transpile_query(final_sql)
            
        # 4. EXECUTE QUERY SAFELY (If query successfully validated)
        execution_result = {
            "success": False,
            "columns": [],
            "rows": [],
            "row_count": 0,
            "execution_time_ms": 0.0,
            "error": "Query failed validation safety tests."
        }
        
        if is_valid and final_sql:
            execution_result = executor.execute_query(final_sql)
            
        return Response({
            "success": is_valid and execution_result["success"],
            "question": question,
            "retrieved_tables": retrieved_table_names,
            "generated_sql": final_sql if final_sql else (generation_attempts[-1]["generated_sql"] if generation_attempts else ""),
            "is_valid": is_valid,
            "validation_error": validation_error,
            "attempts_history": generation_attempts,
            "execution": execution_result
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        print(traceback.format_exc())
        return Response({
            "success": False,
            "error": f"Natural Query processing failed: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
def get_database_tables(request):
    """
    GET API to return details of tables, column definitions, and relations of the connected schema.
    """
    if not ACTIVE_SESSION["connection_url"]:
        return Response({
            "success": False,
            "error": "No database currently connected."
        }, status=status.HTTP_400_BAD_REQUEST)
        
    return Response({
        "success": True,
        "connection_url": ACTIVE_SESSION["connection_url"],
        "dialect": ACTIVE_SESSION["dialect"],
        "provider": ACTIVE_SESSION["provider"],
        "tables": ACTIVE_SESSION["schema_metadata"]
    }, status=status.HTTP_200_OK)
