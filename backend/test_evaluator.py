# test_evaluator.py
from utils.evaluator import evaluator

ideal = "I would reproduce the issue locally, check logs, write unit tests, and use a debugger to isolate the cause. I then propose a fix and add regression tests."
print("Empty:", evaluator.evaluate_answer("", ideal))
print("Short:", evaluator.evaluate_answer("Can we move on?", ideal))
print("Normal:", evaluator.evaluate_answer("I would start by checking logs and reproducing the issue locally, then write a test to lock it down and fix it.", ideal))
