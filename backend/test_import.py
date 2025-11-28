try:
    import fastapi
    import uvicorn
    print("Imports successful")
except ImportError as e:
    print(f"Import failed: {e}")
