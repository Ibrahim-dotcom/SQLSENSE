import os
import traceback
from core.schema_analyzer import SchemaAnalyzer
from core.vector_retriever import VectorRetriever
from core.sql_generator import SQLGenerator
from core.sql_validator import SQLValidator
from core.sql_executor import SQLExecutor

def debug_query():
    print("=== DEBUGGING VIEW LOGIC LOCALLY ===")
    try:
        # Mocking active session
        base_dir = os.path.dirname(os.path.abspath(__file__))
        mock_db_path = os.path.abspath(os.path.join(base_dir, "..", "demo_data", "sqlsense_demo.db"))
        conn_url = f"sqlite:///{mock_db_path}"
        
        print(f"Connecting to database: {conn_url}")
        analyzer = SchemaAnalyzer(conn_url)
        metadata = analyzer.extract_schema()
        descriptions = analyzer.generate_descriptions(metadata)
        
        provider = "fallback"
        api_key = None
        
        retriever = VectorRetriever(api_key=api_key, provider=provider)
        retriever.build_index(descriptions)
        
        executor = SQLExecutor(conn_url)
        dialect = "sqlite"
        
        question = "Show all reviews for products in the Clothing category with rating 5"
        
        # 1. Retrieve tables
        print("1. Retrieving tables...")
        retrieved_table_names = retriever.retrieve_tables(question, k=2)
        print(f"Retrieved: {retrieved_table_names}")
        
        retrieved_descriptions = [
            desc["description"] for desc in descriptions if desc["table_name"] in retrieved_table_names
        ]
        
        # 2. Generator and Validator
        print("2. Generating SQL...")
        generator = SQLGenerator(api_key=api_key, provider=provider)
        validator = SQLValidator(target_dialect=dialect)
        
        current_question = question
        generation_attempts = []
        final_sql = ""
        is_valid = False
        validation_error = None
        max_attempts = 3
        
        for attempt in range(1, max_attempts + 1):
            generated_sql = generator.generate_sql(current_question, retrieved_descriptions, dialect)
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
                
            current_question = validator.get_correction_prompt(generated_sql, validation_error)
            
        print(f"Final generated SQL: '{final_sql}' (Valid: {is_valid})")
        
        if is_valid and final_sql:
            final_sql = validator.transpile_query(final_sql)
            
        # 3. Execution
        print("3. Executing query...")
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
            
        print("Pipeline finished successfully in debug!")
        print(execution_result)
        
    except Exception as e:
        print("\n=== LOCAL DEBUG EXCEPTION DETECTED ===")
        print(traceback.format_exc())

if __name__ == "__main__":
    debug_query()
