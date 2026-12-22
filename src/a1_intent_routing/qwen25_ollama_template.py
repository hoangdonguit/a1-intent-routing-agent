"""Text-only rendering of the pinned Qwen2.5 Ollama template (not HF's)."""
from copy import deepcopy

VERSION = 'qwen25-ollama-system-collation-v1'


def render(messages):
    messages = deepcopy(messages)
    if not messages or any(set(m) != {'role', 'content'} or
            m['role'] not in ('system', 'user', 'assistant') or
            not isinstance(m['content'], str) for m in messages):
        raise ValueError('Only nonempty text chat without tools/images is calibrated')
    systems = [m['content'] for m in messages if m['role'] == 'system']
    collated = []
    for message in messages:
        if collated and collated[-1]['role'] == message['role']:
            collated[-1]['content'] += '\n\n' + message['content']
        else:
            collated.append(message)
    system = '\n\n'.join(systems)
    text = '<|im_start|>system\n' + system + '<|im_end|>\n' if system else ''
    for i, message in enumerate(collated):
        role = message['role']
        last = i == len(collated) - 1
        if role in ('user', 'assistant'):
            text += '<|im_start|>' + role + '\n' + message['content']
            if role == 'user' or not last:
                text += '<|im_end|>\n'
        if last and role != 'assistant':
            text += '<|im_start|>assistant\n'
    return text
