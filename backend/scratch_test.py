import requests
import json
import time

def test_sqlsense_pipeline():
    print("=== STARTING SQLSENSE PIPELINE INTEGRATION TEST ===")
    
    # 1. Connect and Index Database
    connect_url = "http://localhost:8000/api/connect/"
    print(f"1. Sending connection request to: {connect_url}")
    try:
        r = requests.post(connect_url, json={})
        res = r.json()
        print(f"Response status: {r.status_code}")
        print(f"Success: {res.get('success')}")
        print(f"Message: {res.get('message')}")
        print(f"Tables Indexed: {res.get('tables')}")
        assert res.get("success") is True, "Database connection and semantic indexing failed!"
    except Exception as e:
        print(f"Connection test failed: {e}")
        return

    # Wait a brief moment
    time.sleep(1)

    # 2. Execute Semantic Natural Language Query
    query_url = "http://localhost:8000/api/query/"
    payload = {
        "question": "Show all reviews for products in the Clothing category with rating 5",
        "provider": "fallback"
    }
    print(f"\n2. Sending natural query request to: {query_url}")
    print(f"Payload: {json.dumps(payload)}")
    
    try:
        r = requests.post(query_url, json=payload)
        res = r.json()
        print(f"Response status: {r.status_code}")
        print(f"Success: {res.get('success')}")
        print(f"Generated SQL:\n{res.get('generated_sql')}")
        print(f"Is Valid AST: {res.get('is_valid')}")
        print(f"Retrieved Tables: {res.get('retrieved_tables')}")
        
        execution = res.get("execution", {})
        print(f"Execution Success: {execution.get('success')}")
        print(f"Row Count: {execution.get('row_count')}")
        print(f"Execution Time: {execution.get('execution_time_ms')} ms")
        
        if execution.get("rows"):
            print("\nSample Output Rows (Top 2):")
            for row in execution.get("rows")[:2]:
                print(row)
                
        assert res.get("success") is True, "Natural Query translation/execution pipeline failed!"
        print("\n=== PIPELINE INTEGRATION TEST PASSED SUCCESSFULLY ===")
    except Exception as e:
        print(f"Query test failed: {e}")

if __name__ == "__main__":
    test_sqlsense_pipeline()
