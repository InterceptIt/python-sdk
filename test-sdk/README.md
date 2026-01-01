# Intercept Python SDK Test Application

Minimal test application to verify the Python SDK works with the server.

## Setup

1. **Create virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install httpx pydantic typing-extensions pyyaml
   ```

3. **Install the SDK:**
   ```bash
   pip install -e ../python-sdk
   ```

4. **Start the server:**
   ```bash
   cd ../server
   npm start
   ```

5. **Run the test:**
   ```bash
   python test_app.py
   ```

6. **Check server data:**
   ```bash
   python check_server.py
   ```

## What it tests

- ✅ `@intercept` decorator on functions
- ✅ LLM-specific span types
- ✅ Trace and span context managers
- ✅ Data serialization and transport
- ✅ SDK initialization and shutdown