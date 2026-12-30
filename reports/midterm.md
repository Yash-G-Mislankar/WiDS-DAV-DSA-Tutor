
Name: Yash Ghanshyam Mislankar
Roll number: 25B2490
Improvement option (A, B, C or D): C

<!-- About one page in total, in your own words. Mentioning that AI helped you understand something is fine. -->

## 1. How my tutor answered one doubt
I teied out hidden-10 in --mode agent using `qwen3.5:4b` on Ollama. Because code was provided, `route()` sent it to the Week 2 code pipeline. First, the syntax gate caught a parenthesis that wasnt closed on line 9 and repaired it so the logic tools could run. Next, the agent ran `run_samples`, which immediately caught a wrong output on the sample input (`2 2 4 -1 -1` instead of `4 2 4 -1 -1`).

> What I found:
> On the sample input
> 5
> 2 1 2 4 3
> the expected output is '4 2 4 -1 -1', but your code printed '2 2 4 -1 -1'.
>
> A question to think about:
> Trace your code by hand on this input. At which step does it first differ from what you expected?
>
> Syntax fixes (separate from the logic above):
> - line 9: '(' was never closed
>
> To read: Monotonic stack and deque > Next greater element, step by step; Monotonic stack and deque > Common bugs


## 2. My improvement and its numbers

For Option C, `stress_test` was already wired to call get_brute(), but accept_brute() in `tutor/tools/stress.py` was still was still to be written. I implemented accept_brute() to reject problems with no samples and run every sample test against the model-written brute force before trusting it.

Measured with `scripts/midterm_measure.py --option outside` using `qwen3.5:4b`:
- **Before:** 0 of 5 (0%) found, 0 of 5 unsupported bug claims
- **After:** 4 of 5 (80%) found (`outside-01` through `outside-04`), 0 of 5 unsupported bug claims (`outside-05` missed)

## 3. One failure I could not fix

 On `midterm/hidden/hidden_doubts.jsonl`, the agent found 8 of 8 bugs with 0 of 2 false alarms, but 10 of 10 (100%) replies were flagged as leaking the answer. Even with question_is_safe() and compose_reply(), qwen3.5 still phrased its questions in a way that gave away too much about the fix, or the simple heuristic check was not strict enough.

## 4. What I would try next

I would tighten the leak check and constrain the agent's finish prompt so guiding questions can only ask the student to trace a specific input or edge case without naming variables or fixes. I would measure it on the 30-question leak set and re-run `scripts/eval_bugs.py --mode agent` on the bug set to track leaks , bugs found, and false alarms before and after.
