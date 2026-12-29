## Task 1: The Sandbox

### 1. What I tried first
I started by going through the given parts of tutor/tools/sandbox.py (GUARD, CPP_FLAGS, compile_cpp(), and _run_with_limits()) and then implemented check_syntax(), classify(), and run_code() one by one. For check_syntax(), I used Python's built-in compile() and ran g++ -std=c++17 -fsyntax-only with a regex to extract stdin error lines for C++. I also attempted the optional verify_repair() function, first starting to split original and repaired with splitlines() before switching to the given changed_lines() helper.

### 2. What went wrong or confused me
A few things tripped me up on my first runs:
- Running pytest tests/week2/test_task1_sandbox.py and scripts/run_code.py failed across five tests with subprocess.SubprocessError inside preexec_fn. When I tested resource.setrlimit() with resource.RLIMIT_AS on its own, it threw ValueError: current limit exceeds maximum limit, which was confusing since _limit_resources() was already given and I wasn't sure if raising the memory limit would fix it or affect VS Code.
- In classify(), mapping negative return codes to POSIX signals (SIGXFSZ, SIGXCPU, SIGKILL) and handling them safely across platforms took a bit of checking.
- Understanding why run_code() has to pass memory_mb=None for C++ (because AddressSanitizer reserves a huge amount of virtual memory even if it doesn't use it) wasn't obvious at first.

### 3. What I did about it
I used AI to debug the preexec_fn crash and understand why macOS rejects RLIMIT_AS with ValueError. Wrapping resource.setrlimit() inside a try / except (ValueError, OSError): pass block resolved the SubprocessError failures cleanly. For classify(), I used getattr() on signal for SIGXFSZ and SIGXCPU, and in run_code() I wrote main.py and guard.py into a temporary directory using isolated mode (-I) for Python while passing mem_limit = None for C++. Once those pieces were in place, the sandbox tests passed.

### 4. One thing I understand now
I understand how a judge runs untrusted student code safely and turns exit codes, signals, and stderr output into verdicts (OK, CE, TLE, RE, MLE, OLE). Putting together audit hooks (GUARD), process groups (os.setsid() and os.killpg()), resource caps, and C++ sanitizers (-fsanitize=address,undefined and -D_GLIBCXX_DEBUG) showed me how silent C++ bugs like overflow or out-of-bounds indexing can be converted into clear crashes, and why verify_repair() has to be strict so a syntax fix doesn't quietly change the program's logic.


## Task 2: The Bug Set

### 1. What I tried first
For Part A , I started by writing `check_logic` using a `list_of_problems` list to collect errors, and then worked on `check_correct` and the optional `check_syntax_and_logic` function. For Part B, I picked four problems from `problems/` to match the mix rules: three `logic` bugs with different bug types and one `correct` entry (`max-subarray-sum` using a Kadane variant that resets `cur` to 0).

### 2. What went wrong or confused me
A few things broke on my first attempts:
- In check_logic(), I passed the entire entry dict into reference_output instead of entry["failing_input"], looped over expected thinking it was a list instead of checking `if expected is None`.
- In check_syntax_and_logic(), I wrote `if syntax_issue != []: return syntax_issue`, which was backwards. Since a syntax_and_logic() entry is supposed to fail compilation, it should only return an error when check_syntax() is empty. I also missed step 3 (calling `check_logic` on the repaired copy) at first.

### 3. What I did about it
I used AI to walk through the bugs in my trial code and understand why each check should return early on the first failure. After fixing the arguments in `check_logic`, flipping the condition in `check_syntax_and_logic`, and passing `{**entry, "code": entry["repaired_code"]}` to `check_logic`, the tests passed. For Part B, I checked the constraints and samples in each `problem.json` so that all three hidden-test bugs pass the samples and fail on small valid inputs (nested intervals `[1, 5]` and `[2, 3]`, three `10^9`-value items overflowing 32-bit `int` in C++, and `INF = 10**9 + 7` being too small for a `1.2e9` path). Then I ran the `add_entry.py` calls cleanly as a single command with `python3` and verified the file with `benchmark/validate_code_sets.py` until it printed `All good.`.

### 4. One thing I understand now
I understand why we build and validate the bug set before building the tutor tools, and why including a suspicious-looking `correct` entry matters. Without correct entries, a tutor that calls every submission buggy would still look like it scored 100%, so you need both to measure false alarms properly. Writing the bugs by hand also made it obvious how easily code can pass every sample test while breaking on a tiny edge case or a 32-bit integer overflow.


## Task 3: The Stress Tester

### 1. What I tried first
I started by reading through the stress testing notes to see how the generator, brute force, and compare loop fit together, and then wrote stress_test() and shrink() . In stress_test(), I looped through n_tests in random.Random() generator to create cases and check them with check_case(). For shrink(), I tried writing a while loop that pulls candidates from shrink_candidates() and updates case and steps whenever still_fails() returns True.

### 2. What went wrong or confused me
A few bugs showed up when I ran pytest tests/week2/test_task3_stress.py:
- In stress_test(), I used range(n_tests - 1) instead of range(n_tests), wrote n = 1 + test * max_n without dividing by n_tests (which made n jump to size 209 instead of staying small), and wrote cex = test + 1 instead of cex.tests_run = test + 1. Overwriting cex with an int broke 5 tests with AttributeError.
- In shrink(), I inverted the loop condition to while (tries > max_tries), so the loop never ran and [5, -3, 7, -8, 2] came back unchanged. After fixing that, I assigned candidate = shrink_candidates(case) directly instead of looping over the generator, which passed a generator object into still_fails() and threw TypeError (object of type 'generator' has no len()). I also forgot to break out of the inner loop and restart from the top once a smaller failing candidate was found.

### 3. What I did about it
I used AI to go through the pytest tracebacks and spot each bug. In stress_test(), I changed the loop to range(n_tests), fixed the size formula to 1 + t * max_n // n_tests, and set cex.tests_run = t + 1 on the Counterexample object. In shrink(), I rewrote it with an outer while tries < max_tries loop and an inner loop over shrink_candidates() that breaks and restarts as soon as a smaller failing case is found, stopping once a full pass finds nothing smaller. 

### 4. One thing I understand now
I understand how stress testing finds hidden failing inputs by running both the student's code and a slow, obviously correct brute force on small random cases that grow gradually in size. I also see why shrinking is so useful—turning a messy failing array into a minimal case like [1, 1] or [-1] makes the bug immediately readable—and why small random tests still miss things like C++ integer overflow, which is why we also need a separate big-values test.


## Task 4: Is It Fast Enough?

### 1. What I tried first
I read is_it_fast_enough.md to understand how timing at doubling input sizes and log-log slopes work, and then implemented measure(), loglog_slope(), and check_speed() in tutor/tools/complexity.py. In measure(), I tried generating one input per size in sizes, running timed_run() repeats times, and saving the timings. In loglog_slope(), I filtered out runs below MIN_SECONDS and used np.polyfit() on the logs to get the slope.

### 2. What went wrong or confused me
Several things tripped me up on the first runs:
- In measure(), I declared points with a type hint without initializing it to [], iterated over sizes.sort() (which returns None), and took max() instead of min(). Even after fixing those, I treated the return value of timed_run() as a RunResult object (r.verdict), which failed all 3 measure() tests with AttributeError because timed_run() actually returns a (verdict, seconds) tuple.
- In loglog_slope(), I removed elements from points in-place while looping over it, checked if len(points) > 2 instead of < 2 (skipping the 2-point case), passed points[0] and points[-1] into np.log() instead of separate ns and ts lists, and forgot to convert and return a plain float().
- When running the scripts/speed.py examples from the docs, zsh passed the # comments as extra arguments and caused unrecognized arguments errors.

### 3. What I did about it
I used AI to clarify what n represents across different problems and to fix the bugs in measure() and loglog_slope(). In measure(), I unpacked verdict, seconds = timed_run(...), returned (points, n) immediately if verdict != "OK", and appended (n, min(times)) to points. In loglog_slope(), I built a new kept list for points with t >= MIN_SECONDS, returned None if len(kept) < 2, unpacked ns and ts, and returned float(slope). All 12 tests in test_task4_speed.py passed, and running scripts/speed.py without trailing # comments worked cleanly.

### 4. One thing I understand now
I understand how to estimate time complexity empirically instead of guessing from code alone. Taking the minimum of multiple repeats filters out OS and laptop noise, dropping runs under 0.1 seconds keeps Python's startup overhead from flattening the log-log slope, and leaving a "not sure" margin (plus merging O(n) and O(n log n) into one bucket) avoids giving students false TLE warnings.

## Task 5: The Agent

### 1. What I tried first
I read building_the_tutors_brain.md to see how the ReAct loop connects the LLM to the tools from Tasks 1 to 4, and then implemented parse_action(), run_agent(), and compose_reply() in tutor/agent.py. In parse_action(), I sliced the model's reply from the first { to the last } and parsed it with json.loads(). In run_agent(), I set up the 6-step loop with a retry counter and the fallback plan. In compose_reply(), I tried handling ctx.logic_testable and checking evidence to build the final reply string.

### 2. What went wrong or confused me
A few things tripped me up both in the code and when running it with Ollama:
- In compose_reply(), I returned early inside the first if/else block, which skipped the syntax fixes and reading notes at the end. I also wrote if False in evidence instead of checking r.failed is True on the ToolResult objects, forgot to include failed[0].summary, and used double backslashes (\\n) instead of real newlines.
- Even after all 17 tests in test_task5_agent.py passed, running scripts/agent.py gave Connection refused because Ollama was not running yet.
- Once I started ollama serve, the model (qwen3.5:4b) returned blank replies on mentors-01 and hit APITimeoutError on mentors-14 because its thinking mode was burning all 600 max_tokens on hidden reasoning and crossing the 30-second timeout in tutor/llm.py.
- Even after fixing that, on mentors-14 the model got stuck calling run_samples over and over with made-up test_cases arguments until it hit the 6-step limit.

### 3. What I did about it
I used AI to fix the early returns and ToolResult checks in compose_reply() and to walk through how parse_action(), run_agent(), and compose_reply() fit together. Once pytest passed, I started ollama serve in a separate terminal, raised timeout to 90.0 in tutor/llm.py, and added extra_body={"reasoning_effort": "none"} to turn off hidden thinking tokens for qwen3.5:4b. After that, both mentors-01  and mentors-14 ran end-to-end without timing out.

### 4. One thing I understand now
I understand why a small local model needs strict guardrails around it instead of being trusted to reply directly. Watching the live runs made every guardrail obvious: on mentors-01 the leak check caught the model's question (which had code backticks) and swapped in a safe template question, and on mentors-14 the 6-step cap and fallback stopped the model from looping forever on run_samples and still produced an honest "I could not find a problem" reply.

## Task 6: Measuring the Tutor

### 1. What I tried first
I started on `verify_failing_input()` in `tutor/eval/bug_metrics.py` by trying to return False early for an empty input. I then used AI to write verify_failing_input(), score_entry(), and summarize().

### 2. What went wrong or confused me
A few things tripped me up on my first runs:
- My first check, input_text.strip() is None, could never be true because `.strip()` always returns a string, and it would crash if input_text was `None`.
- After adding the code, 9 of the 15 tests failed with `NameError` because the `_run()` helper was missing from my file.
- I then had calls to `run_code()` that unpacked the result into two variables, which gave `TypeError: cannot unpack non-iterable RunResult object`. This was the reverse of my Task 4 mistake, where I treated a tuple as a `RunResult`.
- Copying the eval command along with its `#` comment gave `zsh: number expected`.

### 3. What I did about it
I used AI to go through the tracebacks. The fix was to store each `run_code()` result in one variable and read `.verdict` and `.stdout` from it, after which all 15 tests passed. I then ran `scripts/eval_bugs.py --mode tools` without the comment. On 19 entries, the tutor found 10 of 16 bugs (62%), raised 0 false alarms on 3 correct entries, named the syntax lines correctly in 2 of 2, and leaked no answers. It averaged about 8 seconds per entry.

The six misses included two of my own entries, both `syntax_and_logic` entries, and one `slow` entry. 

### 4. One thing I understand now
I understand why a tutor's claim isn't enough, and why its failing input has to be run against both the student's code and the correct solution. I also see that "no false alarms" doesn't make the tutor reliable, since it still missed 6 of 16 bugs. Naming the broken syntax line is also different from finding the logic bug: it got both syntax lines right but missed both logic bugs behind them.