import time
import sqlalchemy
from sqlalchemy import create_engine, text

class SQLExecutor:
    def __init__(self, connection_url: str):
        """
        Initializes the SQL executor.
        Args:
            connection_url: Connection string for the target database (e.g., sqlite:///demo_data/sqlsense_demo.db).
        """
        self.connection_url = connection_url
        self.engine = create_engine(connection_url)

    def execute_query(self, sql: str) -> dict:
        """
        Executes a SELECT query inside a sandboxed read-only transaction.
        Automatically rolls back the transaction to guarantee that no destructive
        actions (INSERT/UPDATE/DELETE/DROP) can persist, even if they bypass the validator.
        
        Returns:
            dict: {
                "success": bool,
                "columns": list of str,
                "rows": list of dict,
                "row_count": int,
                "execution_time_ms": float,
                "error": str or None
            }
        """
        start_time = time.perf_counter()
        
        # Security double-check: Query must be read-only at string level
        clean_sql = sql.strip()
        sql_lower = clean_sql.lower()
        if not (sql_lower.startswith("select") or sql_lower.startswith("with") or sql_lower.startswith("show") or sql_lower.startswith("describe") or sql_lower.startswith("explain") or sql_lower.startswith("--")):
            return {
                "success": False,
                "columns": [],
                "rows": [],
                "row_count": 0,
                "execution_time_ms": 0.0,
                "error": "Security Block: Only SELECT or read-only statements are allowed for execution."
            }

        conn = None
        trans = None
        try:
            conn = self.engine.connect()
            # Start transaction explicitly
            trans = conn.begin()
            
            # Execute query
            result = conn.execute(text(clean_sql))
            
            # Extract column names and row values
            columns = list(result.keys()) if result.returns_rows else []
            rows = []
            if result.returns_rows:
                for row in result:
                    # Convert row tuple to dictionary
                    rows.append(dict(zip(columns, row)))
            
            # Explicit transaction rollback - sandboxing guarantee!
            # Even if an insert/update query executed, it will be discarded here
            trans.rollback()
            
            end_time = time.perf_counter()
            exec_time = (end_time - start_time) * 1000.0
            
            return {
                "success": True,
                "columns": columns,
                "rows": rows,
                "row_count": len(rows),
                "execution_time_ms": round(exec_time, 2),
                "error": None
            }
            
        except Exception as e:
            # Rollback transaction on failure
            if trans:
                try:
                    trans.rollback()
                except Exception:
                    pass
            
            end_time = time.perf_counter()
            exec_time = (end_time - start_time) * 1000.0
            
            return {
                "success": False,
                "columns": [],
                "rows": [],
                "row_count": 0,
                "execution_time_ms": round(exec_time, 2),
                "error": f"Database Execution Error: {str(e)}"
            }
            
        finally:
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass

# Standalone testing
if __name__ == "__main__":
    # Create an in-memory SQLite database for testing
    from sqlalchemy import create_engine
    test_url = "sqlite:///:memory:"
    engine = create_engine(test_url)
    with engine.connect() as test_conn:
        test_conn.execute(text("CREATE TABLE test (id INT, val TEXT)"))
        test_conn.execute(text("INSERT INTO test VALUES (1, 'A'), (2, 'B')"))
        test_conn.commit()
        
    executor = SQLExecutor(test_url)
    
    # 1. Test SELECT query
    res1 = executor.execute_query("SELECT * FROM test;")
    print("Select result success:", res1["success"])
    print("Columns:", res1["columns"])
    print("Rows:", res1["rows"])
    
    # 2. Test Sandboxed Insert rollback check
    # Try inserting a third record and then check if it was discarded
    res2 = executor.execute_query("INSERT INTO test VALUES (3, 'C');")
    print("Insert result success:", res2["success"]) # Should fail at string-level validation
    
    # Let's check with an raw SELECT to verify no new row is present
    res3 = executor.execute_query("SELECT * FROM test;")
    print("Select after insert check (should remain 2 rows):", len(res3["rows"]))
