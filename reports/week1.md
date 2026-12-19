# Week 1 Report: Yash Ghanshyam Mislankar (Yash-G-Mislankar)

## Setup
- LLM provider and model: Gemini (`gemini-3.5-flash-lite`)
- Embedding model: `BAAI/bge-small-en-v1.5`
- Levels completed per task (e.g. T0: 1-2-3, T1: 1-2, ...): T0: 1-2-3, T1: 1-2-3, T2: 1-2-3, T3: 1-2-3, T4: 1-2-3, T5: 1-2-3

## Task 0: First LLM call
- Best hallucination caught:
  - **Question:** How does Duval's algorithm for Lyndon factorization work, what invariant does it maintain, and what are its time and auxiliary space complexities? (`--no-rag`)
  - **LLM Answer:** The model claimed `"bab"` is a valid Lyndon word, stated that in Case 3 ($s[j] < s[k]$) you reset `i = j` after outputting blocks, claimed $s[i \dots k-1]$ is the primitive root $u$, and said Case 2 ($s[j] > s[k]$) means the pre-simple word is strictly *greater* than its shifts and should be locked in immediately.
  - **Correct answer:** `"bab"` is not a Lyndon word (its cyclic shift `"abb"` is lexicographically smaller; its factorization is `"b" + "ab"`). A Lyndon word must be strictly smaller than all proper cyclic shifts. In Duval's algorithm, the repeating Lyndon word $u$ has length $j - k$ (not $k - i$), Case 2 extends the current simple candidate without locking it in, and Case 3 advances `i += j - k` repeatedly while `i <= k` (leaving `i` at the start of the leftover partial prefix rather than jumping to `j`).
  - **Why the model got it wrong:** Duval's algorithm is a niche string algorithm with subtle three-pointer invariants that appear far less often in training data than standard textbook topics like binary search or merge sort. Without reference text, the lightweight model pattern-matched plausible-sounding string-algorithm terminology instead of tracing the exact pointer mechanics.
- **System prompt effect:** Changing only the system prompt completely changed the model's tone, structure, and length—from a concise, structured beginner explanation with a small example to a playful pirate persona using nautical metaphors for the exact same DSA concept.
- **Level 3 measurements & temperature experiment:**
  - **Average latency & tokens per call:** `0.77s` average latency and `88` average tokens per call across `6` calls (logged via `tutor/llm.py` `LOG` and `summary()`).
  - **Temperature effect (`0.0` vs. `1.0`):** At `temperature=0.0`, all 3 runs produced identical (or nearly identical) wording and analogies; at `temperature=1.0`, each run varied noticeably in phrasing, sentence structure, and the analogy chosen. We use `temperature=0` for experiments to keep evaluations reproducible so metric differences reflect changes to our retrieval/prompt pipeline rather than random sampling variance.

## Task 1: Corpus and chunking
| | fixed-size | heading-based |
|---|---|---|
| chunks | 1858 | 1048 |
| min / median / max size | 108 / 1000 / 1000 | 31 / 966 / 15775 |

- A badly cut fixed-size chunk and why it would hurt search:
  `algebra/binary-exp.md#f5` starts mid-sentence (`).`), mixes two unrelated applications (Fibonacci matrix exponentiation and applying a permutation $k$ times), and cuts the C++ `applyPermutation` function right through a variable name (`for(int i = 0; i < seq`). Mixing topics dilutes both keyword and embedding relevance, and splitting the code block means even when the chunk is retrieved, the LLM receives incomplete code and has to guess the rest.
- One design decision you made, and why:
  Tracked an `in_code` boolean toggle across triple-backtick (` ``` `) fences so C++ lines starting with `#` (like `#include`) inside code blocks are never misread as Markdown headings, and dropped noise sections (such as `Practice Problems` and `References`) along with their nested `###` subsections so link lists do not pollute retrieval. (Note: Task 2 later showed a typo heading `"Practise Problems"` in `knapsack.md` slipped through, and the heading-based max size of `15,775` chars shows a few huge sections could still benefit from sub-splitting.)

## Task 2: BM25
- Worked example result (your scores for "negative weights"):
  - Doc 0 (`dijkstra ... non negative weights`): `1.4055`
  - Doc 1 (`bellman ford ... negative weights ... negative cycles`): `1.6280` *(ranked #1 because `negative` appears twice)*
  - Doc 2 (`fenwick tree ...`): `0.0000`
  - Doc 3 (`segment tree ...`): `0.0000`
- Queries where BM25 worked / failed, and why:
  - **Worked well:** `"fenwick tree prefix sum"` — all top 5 results came from `data_structures/fenwick.md` (scores `16.118` down to `13.450`) because high-IDF technical keywords (`fenwick`, `tree`, `sum`) matched the article verbatim.
  - **Failed completely:** `"how do I order tasks so each comes after the ones it depends on"` — missed topological sort entirely; `#1` was `dynamic_programming/knapsack.md#14` (`12.042`, `"Practise Problems"`) because AtCoder URLs repeated the token `tasks`. Classic vocabulary mismatch: the query never used `topological` or `DAG`.
  - **Partially failed:** `"can I paint a graph with two colours"` — `graph/bipartite-check.md#0` ranked `#2` (`5.978`), losing 2-to-1 to `graph/tree_painting.md#0` (`12.005`) because rare token `paint` matched literally while British `colours` missed `color`/`colored` and the query omitted `bipartite`.
- *(Level 3)* speed before/after, library comparison, best k1/b:
  Not attempted (completed Levels 1–2).

## Task 3: Embeddings
| query | BM25 good? | embeddings good? |
|---|---|---|
| `"fenwick tree prefix sum"` | Yes — top 5 all `data_structures/fenwick.md` | Yes — top 3 all `data_structures/fenwick.md` (`0.792`–`0.779`) |
| `"can I paint a graph with two colours"` | Partial — `bipartite-check.md` at `#2` behind `tree_painting.md` | No (top-3) — grabbed `hld.md` (repainting edges), `tree_painting.md`, and `disjoint_set_union.md` (painting subarrays); hybrid recovered `bipartite-check.md` at `#4`–`#5` |
| `"how do I order tasks so each comes after the ones it depends on"` | No — fooled by URL token `tasks` in `knapsack.md` | No — retrieved `dijkstra_sparse.md` and `schedules/schedule_two_machines.md` (closer conceptually to job ordering, but still missed `topological-sort.md`) |
| `"How do I solve for an integer exponent x in a^x = b (mod m)..."` | Yes — hit `algebra/discrete-log.md` at `#1` | No — confused by exponent syntax and retrieved `binary-exp.md` and `factoring-exp.md` instead |

- **When does each win, in your own words?**
  BM25 wins whenever the query contains exact technical terms, formulas, or rare identifiers (e.g., `fenwick`, `gcd`, `a^x = b (mod m)`), because exact token matches with high IDF pinpoint the right article immediately. Embeddings (`BAAI/bge-small-en-v1.5`) are less easily fooled by accidental lexical noise like URL tokens and capture broader semantic neighborhoods (e.g., mapping "order tasks" toward scheduling rather than knapsack problem links), though they can still over-index on surface metaphors ("painting" $\rightarrow$ edge/subarray painting; "$a^x \bmod m$" $\rightarrow$ binary exponentiation). Combining both via Reciprocal Rank Fusion (`hybrid`) consistently beats either alone.
- *(Level 3)* **cache & hybrid RRF:**
  - Implemented disk caching in `DenseRetriever` (saving normalized embeddings to a `.npy` file keyed by corpus + model name hash). Encoding all 1,048 chunks took `~11s` across 17 batches on the first run; subsequent runs loaded directly from cache with zero re-encoding.
  - Implemented `reciprocal_rank_fusion(..., k=60)` for `hybrid` retrieval (all 7 Task 3 tests passing), which raised overall Recall@5 from `0.82` (BM25) and `0.74` (Dense) to **`0.88`**.

## Task 4: Benchmark and evaluation

### Results — all questions (20 questions, 1048 chunks)
| retriever | recall@1 | recall@3 | recall@5 | recall@10 | mrr |
|---|---|---|---|---|---|
| bm25 | 0.69 | 0.73 | 0.82 | 0.89 | 0.81 |
| dense | 0.60 | 0.74 | 0.74 | 0.81 | 0.73 |
| hybrid | 0.79 | 0.83 | 0.88 | 0.93 | 0.90 |

### Results — my 10 questions (`Yash-G-Mislankar.jsonl`)
- **BM25:** `10/10` in top-5 (`recall@5 = 1.00`)
- **Dense:** `9/10` in top-5 (`recall@5 = 0.90`; missed `Yash-G-Mislankar-08`)
- **Hybrid:** `10/10` in top-5 (`recall@5 = 1.00`)

### 5 Analyzed Failures (`BAAI/bge-small-en-v1.5` run)

1. **`Yash-G-Mislankar-08` (Dense missed completely; BM25 & Hybrid got it)**
   - *Wanted:* `algebra/discrete-log.md`
   - *Dense top-5:* `algebra/binary-exp.md` (x2), `algebra/factoring-exp.md` (x3)
   - *Why it failed:* **Similar topic won.** Without naming "discrete logarithm," the math phrasing (`a^x = b (mod m)`) caused Dense to lock onto modular exponentiation articles (`binary-exp.md`, `factoring-exp.md`), filling all 5 slots with repeated chunks from those two docs. Hybrid recovered `discrete-log.md` cleanly.

2. **`mentors-02` (Complete miss for both BM25 and Dense; Hybrid fixed it)**
   - *Wanted:* `data_structures/disjoint_set_union.md`
   - *BM25 top-3:* `geometry/halfplane-intersection.md`, `combinatorics/burnside.md`, `graph/bipartite-check.md`
   - *Dense top-3:* `string/string-hashing.md`, `geometry/nearest_points.md`, `geometry/intersecting_segments.md`
   - *Why it failed:* **No-keyword vocabulary mismatch.** Everyday phrasing (*"friend group"*, *"friendships"*) shares almost no terms with DSU. BM25 grabbed literal word matches like *"group"* (`burnside.md`). Neither retriever put DSU in top-5 alone, yet **Hybrid** fused their mid-ranked hits into the top 5.

3. **`mentors-06` (Complete miss for both BM25 and Dense; Hybrid fixed it)**
   - *Wanted:* `graph/topological-sort.md`
   - *BM25 top-3:* `dynamic_programming/intro-to-dp.md`, `graph/finding-cycle.md`, `dynamic_programming/knapsack.md`
   - *Dense top-3:* `schedules/schedule-with-completion-duration.md` (x2), `graph/dijkstra_sparse.md`
   - *Why it failed:* **Vocabulary mismatch + topic confusion.** Without *"topological"* or *"DAG"*, BM25 latched onto generic words like *"tasks"* in DP/problem-list chunks, while Dense focused on greedy job-scheduling articles (`schedules/`). Again, **Hybrid** pushed `topological-sort.md` into the top 5.

4. **`mentors-01` (Partial miss for BM25, Dense, and Hybrid)**
   - *Wanted:* `graph/bellman_ford.md`, `graph/dijkstra.md`
   - *BM25 top-3:* `graph/bellman_ford.md`, `graph/min_cost_flow.md`, `graph/all-pair-shortest-path-floyd-warshall.md`
   - *Dense / Hybrid top-3:* `graph/bellman_ford.md` (x2), `graph/all-pair-shortest-path-floyd-warshall.md`
   - *Why it failed:* **Duplicate chunks crowding out the second gold doc + implicit algorithm name.** All retrievers nailed `bellman_ford.md` at `#1`, but repeated chunks from a single article ate top-5 slots, and because the question never names Dijkstra, remaining slots went to other negative-weight shortest-path articles.

5. **`mentors-07` (Partial miss for BM25, Dense, and Hybrid)**
   - *Wanted:* `string/prefix-function.md`, `string/z-function.md`, `string/rabin-karp.md`
   - *BM25 top-3:* `algebra/fft.md`, `string/suffix-automaton.md`, `string/rabin-karp.md`
   - *Dense top-3:* `string/suffix-automaton.md` (x2), `string/main_lorentz.md`
   - *Hybrid top-3:* `string/suffix-automaton.md` (x2), `string/z-function.md`
   - *Why it failed:* **Duplicate chunks + arguably incomplete `gold_docs`.** Repeated chunks (`suffix-automaton.md` x2) crowded out additional gold docs, and `suffix-automaton.md` also solves linear-time pattern matching even though it isn't listed in `gold_docs`.

- **Key cross-cutting takeaway & recommendation:**
  Across all 20 questions, the dominant failure modes were **vocabulary mismatch on plain-English queries** (`mentors-02`, `mentors-06`), **similar-topic confusion** (`Yash-G-Mislankar-08`, `mentors-06`), and **duplicate chunks from one article crowding out multi-doc recall** (`mentors-01`, `mentors-07`, `mentors-08`). **Recommendation:** Use **`hybrid` (BM25 + Dense via RRF)** as the default retriever (`+0.06` Recall@5 over BM25, `+0.14` over Dense, cutting top-5 misses from 5/6 down to 4 and solving both `mentors-02` and `mentors-06`), and add per-article deduplication or small-section merging next.

## Task 5: RAG with citations

- **Summary line from `compare_baseline.py`:**
  - `hybrid` (10 benchmark questions, `k=5`): `10 questions. RAG answers with at least one citation: 9/10. Answers citing a source that doesn't exist: 0/10. Answers saying 'not in my notes': 1/10.` *(Same headline counts on `bm25`; `dense` dropped to `7/10` cited, `0/10` invalid, `3/10` not in notes.)*
  - With 5 unanswerable `--extra` questions (`hybrid`, `k=5`): `15 questions. RAG answers with at least one citation: 9/15. Answers citing a source that doesn't exist: 0/15. Answers saying 'not in my notes': 6/15.`

- **RAG clearly better (question + why):**
  - **Yash-G-Mislankar-04 (Fenwick tree range update & point query):** RAG directly gave the exact two-update method (`add(l, x)` and `add(r + 1, -x)`) and prefix-sum point query in two concise sentences grounded in `[S1]` (`data_structures/fenwick.md`). The Plain LLM wrote a verbose tutorial that got truncated mid-code by `max_tokens`.
  - **Yash-G-Mislankar-08 (Discrete log, under `hybrid`) & Yash-G-Mislankar-09 (Non-coprime CRT):** RAG stayed complete, concise, and verifiable with citations (`[S1]`/`[S3]`/`[S5]`), whereas the Plain LLM was truncated on 8 of 10 questions (and on **Q10**, Plain LLM also misinterpreted `*` as a multi-character wildcard rather than the single-character wildcard used in FFT matching).

- **Plain LLM better or equal (question + why):**
  - **Yash-G-Mislankar-02 (Why `(a / gcd(a, b)) * b` prevents overflow):** CP-Algorithms (`algebra/euclid-algorithm.md`) only states *"cleverly avoids integer overflows"* in one line, so RAG could only repeat that short statement. Plain LLM explained *why* multiplying first overflows 32/64-bit integers with a concrete numerical example and proved why `a / gcd(a, b)` is always exact.
  - **Yash-G-Mislankar-01 (Largest power of 12 dividing `n!`):** Plain LLM explained factoring $12 = 2^2 \times 3$ and applying Legendre's formula step by step, while RAG only retrieved the 2-sentence problem introduction (`algebra/factorial-divisors.md#0`) and failed to explain the method.

- **RAG failed (question + why):**
  - **Yash-G-Mislankar-03 (Why a single `visited` boolean isn't enough for cycle detection in directed graphs):** RAG returned `"I couldn't find this in my notes."` across every retriever (`bm25`, `dense`, `hybrid`) and every `k` (`2, 5, 10`). Even though `graph/finding-cycle.md` was retrieved at `[S1]`, the article presents the 3-color DFS algorithm without explicitly explaining why a 2-state boolean fails on cross edges, causing strict grounding to trigger a false refusal.
  - **Yash-G-Mislankar-01 (`factorial-divisors.md`) & Yash-G-Mislankar-08 (`discrete-log.md` under `bm25`/`dense`):** Section-level retrieval misses disguised as article-level hits. On Q1, top-5 only pulled the tiny 2-sentence `Introduction` chunk instead of the algorithm chunk; on Q8, `bm25` only pulled the overview stub while `dense` missed `discrete-log.md` completely (retrieving `binary-exp.md` and `factoring-exp.md`) and refused.

- ***(Level 3)* refusal rate on unanswerable questions, citation faithfulness (x/10), prompt experiments:**
  - **Refusal rate on unanswerable questions:** **5/5 (100%)** under `hybrid` (`k=5`) across 3 off-topic questions (*CSS div centering, Raft consensus, CAP theorem*) and 2 adjacent DSA topics absent from CP-Algorithms (*Red-Black tree rebalancing, B+ tree leaf splitting*)—even when the retriever fed it related tree chunks (`treap.md`, `segment_tree.md`, `lca_binary_lifting.md`). In-corpus false refusal rate was **1/10 (10%)** (Q3), with **0/15** invalid citations.
  - **Citation faithfulness:** **8/10 (80%)** under strict grading (**9/10** lenient) across 10 manually audited cited sentences from Q1 (`factorial-divisors.md#0`), Q2 (`euclid-algorithm.md#4`), and Q9 (`chinese-remainder-theorem.md#7`) checked against the full chunks in `data/corpus.jsonl`. Even with `0%` invalid citation IDs, the citation hallucination rate was **10–20%**: in Q1, the model pulled prime factorization ($12 = 2^2 \times 3$) from pretraining memory and still tagged `[S1]` despite that chunk being only a 2-sentence problem statement; in Q2, the second sentence extrapolated the intermediate-size explanation beyond the source text.
  - **Prompt experiment — removing the refusal rule from `SYSTEM_PROMPT` (`hybrid`, `k=5`, 15 questions):** Exact `NOT_FOUND` counts dropped from **6/15 → 0/15**, but out-of-corpus refusals did not actually disappear—the model still refused all 5 extra questions in free-form prose (*"I am sorry, the provided sources do not contain..."*), which broke automated `said_not_found` detection. On in-corpus **Q3**, removing the explicit escape hatch caused the model to stop abstaining and answer from prior knowledge while attaching `[S1]`.
  - **Prompt experiment — varying `k` (`2` vs `5` vs `10`, `hybrid`, 10 questions):** Headline counts stayed flat (`9/10` cited, `0/10` invalid, `1/10` refused) across all three settings, masking big quality shifts:
    - `k=2`: **Q8** collapsed into a 2-sentence stub after losing algorithm chunks `[S3]` and `[S5]`; **Q1** stayed a 1-sentence stub.
    - `k=5`: **Q8** retrieved 3 chunks of `discrete-log.md` and produced a full 4-step BSGS walkthrough; **Q1** still missed its algorithm section.
    - `k=10`: **Q1** finally retrieved enough context to start factoring $12 = 2^2 \cdot 3$, at the cost of doubling prompt noise.
  - **Retriever choice (`k=5`, 10 questions):** Higher Task 4 Recall@5 directly improved RAG outputs:

| Retriever | Task 4 Recall@5 (20 q) | Cited | Invalid | Refusals | Key quality difference |
|---|---|---|---|---|---|
| `dense` | 0.74 | 7/10 | 0/10 | 3/10 | Missed `discrete-log.md` on Q8 (`binary-exp.md` instead); also refused Q1 and Q3 |
| `bm25` | 0.82 | 9/10 | 0/10 | 1/10 | Refused Q3; hit Q1 and Q8 at the article level, but only pulled intro stubs |
| `hybrid` | 0.88 | 9/10 | 0/10 | 1/10 | Refused Q3; pulled 3 chunks of `discrete-log.md`, fixing BM25's stub on Q8 |

## Reflection

- **Article-level metrics hide chunk-level failures:** Even when Recall@5 scored `1.0` on a question (like Q1 and Q8 under BM25), retrieving a short `Introduction` chunk instead of the `Algorithm` or `Proof` chunk still produced useless answers or false refusals. Merging tiny sections (`merge_small_sections`, e.g., gluing `Introduction + Algorithm`) and evaluating at the chunk/section level would address this directly.
- **Syntactic citation checks aren't enough:** `check_citations()` caught `0` invalid IDs across every experiment, yet manual auditing still found 10–20% unfaithful citations where the LLM blended pretraining memory into a valid `[S1]` tag. Measuring true faithfulness requires verifying claims against source text, not just checking citation bounds.
- **Hybrid retrieval and strict grounding are complementary but have clear tradeoffs:** Combining BM25 and Dense via RRF jumped overall Recall@5 from `0.82`/`0.74` to `0.88` and visibly improved multi-chunk answers like Q8. Meanwhile, strict grounding eliminated out-of-corpus hallucinations (`5/5` refusals) and avoided Plain LLM's verbosity/truncation issues (and broken traces like its faulty Dijkstra counterexample), at the cost of terse answers and occasional false refusals whenever the corpus omits an explicit "why" explanation.