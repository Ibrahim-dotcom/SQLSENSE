import sqlalchemy
from sqlalchemy import create_engine, inspect

class SchemaAnalyzer:
    def __init__(self, connection_url: str):
        """
        Initializes the schema analyzer with a database connection URL.
        Supports standard database connection strings (SQLite, PostgreSQL, MySQL, Oracle, etc.).
        """
        self.connection_url = connection_url
        self.engine = create_engine(connection_url)
        
    def extract_schema(self) -> dict:
        """
        Extracts structural metadata of the database including tables, columns, and foreign keys.
        Returns:
            dict: Structured metadata layout of the schema.
        """
        metadata = {}
        inspector = inspect(self.engine)
        
        table_names = inspector.get_table_names()
        for table in table_names:
            metadata[table] = {
                "columns": [],
                "primary_keys": [],
                "foreign_keys": []
            }
            
            # Extract columns
            columns = inspector.get_columns(table)
            for col in columns:
                metadata[table]["columns"].append({
                    "name": col["name"],
                    "type": str(col["type"]),
                    "nullable": col.get("nullable", True)
                })
                
            # Extract primary keys
            pk = inspector.get_pk_constraint(table)
            if pk and "constrained_columns" in pk:
                metadata[table]["primary_keys"] = pk["constrained_columns"]
                
            # Extract foreign keys
            fks = inspector.get_foreign_keys(table)
            for fk in fks:
                for idx, col_name in enumerate(fk["constrained_columns"]):
                    metadata[table]["foreign_keys"].append({
                        "column": col_name,
                        "referred_table": fk["referred_table"],
                        "referred_column": fk["referred_columns"][idx]
                    })
                    
        return metadata

    def generate_descriptions(self, metadata: dict) -> list:
        """
        Converts the raw schema metadata into semantic natural language descriptions.
        Each description serves as a text document for the FAISS vector index.
        Returns:
            list of dicts containing 'table_name' and 'description'.
        """
        descriptions = []
        for table, details in metadata.items():
            # Format columns list
            col_strings = []
            for col in details["columns"]:
                col_name = col["name"]
                col_type = col["type"]
                
                # Check constraints
                is_pk = col_name in details["primary_keys"]
                fk_info = next((fk for fk in details["foreign_keys"] if fk["column"] == col_name), None)
                
                constraint_str = ""
                if is_pk:
                    constraint_str = " (Primary Key)"
                elif fk_info:
                    constraint_str = f" (Foreign Key referencing {fk_info['referred_table']}.{fk_info['referred_column']})"
                    
                col_strings.append(f"{col_name} ({col_type}){constraint_str}")
            
            columns_desc = ", ".join(col_strings)
            
            # Format foreign key relations explicitly for retrieval context
            relation_desc = ""
            if details["foreign_keys"]:
                relations = []
                for fk in details["foreign_keys"]:
                    relations.append(f"links {table}.{fk['column']} to {fk['referred_table']}.{fk['referred_column']}")
                relation_desc = " Relations: " + "; ".join(relations) + "."
                
            desc_text = f"Table '{table}' contains columns: {columns_desc}.{relation_desc}"
            descriptions.append({
                "table_name": table,
                "description": desc_text
            })
            
        return descriptions

# Quick standalone test execution
if __name__ == "__main__":
    import json
    # Use SQLite memory database as a quick test
    test_url = "sqlite:///:memory:"
    engine = create_engine(test_url)
    with engine.connect() as conn:
        conn.execute(sqlalchemy.text("CREATE TABLE users (id INT PRIMARY KEY, name VARCHAR(50), age INT)"))
        conn.execute(sqlalchemy.text("CREATE TABLE posts (id INT PRIMARY KEY, user_id INT, title TEXT, FOREIGN KEY(user_id) REFERENCES users(id))"))
        
    analyzer = SchemaAnalyzer(test_url)
    meta = analyzer.extract_schema()
    descs = analyzer.generate_descriptions(meta)
    print(json.dumps(descs, indent=2))
