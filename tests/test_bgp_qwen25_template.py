from copy import deepcopy
import unittest
from a1_intent_routing.qwen25_ollama_template import render


class Qwen25TemplateTest(unittest.TestCase):
    def test_systems_are_gathered_once_even_after_user(self):
        messages = [{'role': 'system', 'content': 'A'}, {'role': 'user', 'content': 'Q'},
                    {'role': 'system', 'content': 'B'}]
        original = deepcopy(messages)
        self.assertEqual(render(messages), '<|im_start|>system\nA\n\nB<|im_end|>\n'
                         '<|im_start|>user\nQ<|im_end|>\n<|im_start|>assistant\n')
        self.assertEqual(messages, original)

    def test_consecutive_users_merge_and_last_assistant_is_open(self):
        self.assertEqual(render([{'role': 'user', 'content': 'Q'}, {'role': 'user', 'content': 'R'},
                                 {'role': 'assistant', 'content': 'answer'}]),
                         '<|im_start|>user\nQ\n\nR<|im_end|>\n<|im_start|>assistant\nanswer')

    def test_tools_images_and_unknown_roles_are_rejected(self):
        for value in ([], [{'role': 'tool', 'content': 'x'}],
                      [{'role': 'user', 'content': 'x', 'images': []}]):
            with self.assertRaises(ValueError):
                render(value)
