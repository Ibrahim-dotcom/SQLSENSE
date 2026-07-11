import sqlglot
import sqlglot.expressions as exp

class SQLValidator:
    def __init__(self, target_dialect: str = "sqlite"):
        """
        Initializes the SQL validator with the target database dialect.
        Args:
            target_dialect: 'sqlite', 'postgres', 'mysql', or 'oracle'.
        """
        self.target_dialect = target_dialect.lower() if target_dialect else "sqlite"
        
        # Map input dialect names to standard SQLGlot dialect names
        self.dialect_map = {
            "sqlite": "sqlite",
            "postgresql": "postgres",
            "postgres": "postgres",
            "mysql": "mysql",
            "oracle": "oracle"
        }
        self.sqlglot_dialect = self.dialect_map.get(self.target_dialect, "sqlite")

    def validate_sql(self, sql: str) -> dict:
        """
        Parses the SQL query, checks for syntax errors, and validates read-only security safety rules.
        Returns:
            dict: {
                "valid": bool,
                "error": str or None,
                "error_type": 'syntax' | 'security' | None,
                "parsed_expression": exp.Expression or None
            }
        """
        clean_sql = sql.strip().rstrip(";")
        
        # 1. Syntax Parsing Check
        try:
            parsed = sqlglot.parse_one(clean_sql)
        except sqlglot.errors.ParseError as e:
            # Try to parse with the specific target dialect if generic fails
            try:
                parsed = sqlglot.parse_one(clean_sql, read=self.sqlglot_dialect)
            except sqlglot.errors.ParseError as target_err:
                return {
                    "valid": False,
                    "error": f"SQL Syntax Error: {str(target_err)}",
                    "error_type": "syntax",
                    "parsed_expression": None
                }
            except Exception as other_err:
                return {
                    "valid": False,
                    "error": f"SQL Parsing Exception: {str(other_err)}",
                    "error_type": "syntax",
                    "parsed_expression": None
                }
        
        # 2. Read-Only Security Safety Check
        # We search the AST (Abstract Syntax Tree) for destructive command nodes
        destructive_nodes = (
            exp.Drop, 
            exp.Delete, 
            exp.Update, 
            exp.Insert, 
            exp.Alter, 
            exp.Create # Block creating tables/views for pure query safety
        )
        
        found_destructive = []
        for node_type in destructive_nodes:
            for node in parsed.find_all(node_type):
                found_destructive.append(node.__class__.__name__.upper())
                
        # Double check with simple token/keyword safety scanning as a secondary layer
        unsafe_keywords = ["drop", "delete", "update", "insert", "alter", "truncate", "create table", "create view"]
        sql_lower = clean_sql.lower()
        for kw in unsafe_keywords:
            # Match word boundary to avoid false positives (e.g. column named "status_updated")
            import re
            if re.search(r'\b' + re.escape(kw) + r'\b', sql_lower):
                found_destructive.append(kw.upper())
                
        if found_destructive:
            return {
                "valid": False,
                "error": f"Security Policy Violation: Unsafe destructive actions detected ({', '.join(set(found_destructive))}). Only SELECT statements are permitted.",
                "error_type": "security",
                "parsed_expression": parsed
            }
            
        return {
            "valid": True,
            "error": None,
            "error_type": None,
            "parsed_expression": parsed
        }

    def transpile_query(self, sql: str) -> str:
        """
        Translates SQL query to the target database engine dialect.
        """
        try:
            # SQLGlot translates easily across dialects
            transpiled = sqlglot.transpile(sql, write=self.sqlglot_dialect)[0]
            return transpiled
        except Exception as e:
            print(f"Transpile failed: {e}. Returning original query.")
            return sql

    def get_correction_prompt(self, failed_sql: str, error_message: str) -> str:
        """
        Generates the corrective instruction to feed back to the LLM.
        """
        return f"""The SQL query you previously generated failed validation checks.
FAILED SQL:
{failed_sql}

ERROR FEEDBACK:
{error_message}

Please correct the query:
1. Fix the syntax error or safety violation mentioned in the feedback.
2. Ensure you ONLY use valid columns and tables that actually exist in the schema context provided.
3. Return ONLY the corrected SQL query inside a markdown block:
```sql
SELECT ...
```
"""

# Standalone testing
if __name__ == "__main__":
    validator = SQLValidator(target_dialect="sqlite")
    
    # Test valid query
    r1 = validator.validate_sql("SELECT name, price FROM products WHERE category = 'Electronics' LIMIT 5;")
    print("Valid test:", r1["valid"], "| Error:", r1["error"])
    
    # Test destructive query
    r2 = validator.validate_sql("DELETE FROM customers WHERE customer_id = 5;")
    print("Destructive test:", r2["valid"], "| Error:", r2["error"])
    
    # Test syntax error
    r3 = validator.validate_sql("SELECT name FROM products WHERE GROUP BY category;")
    print("Syntax error test:", r3["valid"], "| Error:", r3["error"])
    
    # Test dialect transpile
    mysql_val = SQLValidator(target_dialect="mysql")
    t1 = mysql_val.transpile_query("SELECT name FROM products LIMIT 5;")
    print("Transpiled query (MySQL):", t1)
