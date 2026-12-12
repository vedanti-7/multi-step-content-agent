# test_logger.py
from logger import log_tool_call

@log_tool_call
def fake_search(query):
    return [{"title": "Test", "url": "https://example.com"}]

fake_search("hello")