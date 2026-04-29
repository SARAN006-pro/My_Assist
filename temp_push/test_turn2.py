import sys
sys.path.insert(0, '.')
from core import llm

messages = [
    {'role': 'user', 'content': 'What is 100-37?'},
    {'role': 'assistant', 'content': '', 'tool_calls': [{'id': 'call1', 'type': 'function', 'function': {'name': 'run_python', 'arguments': '{"code": "100-37"}'}}]},
    {'role': 'user', 'content': '[TOOL_RESULT] tool_call_id=call1 content="63"'}
]

resp = llm.complete(messages, system='You are JARVIS. Be concise.', tools=None, max_tokens=100)
print('stop_reason:', resp.stop_reason)
print('content:', repr(resp.content[:100]))