# R17-T059 Evaluation Conclusion: Observed Trade-Offs

Across the fixed 13-case local dataset (`EVALUATION_DATASET`), the three controlled router configurations produced exact expected vs. actual counts:

1. **`strict_fallback_on_ambiguity`** (`9/13` = `69.2%`, `9` fallbacks, `0.1993 ms`):
   Safe against false positives, but routing every ambiguous dual-intent request to `fallback` rejects inputs (`ambiguous_help_first`, `ambiguous_calculate_first`) that an explicit priority policy can resolve cleanly.
2. **`strict_priority`** (`11/13` = `84.6%`, `7` fallbacks, `0.0955 ms`):
   Introducing documented priority `support (1) > calculator (2) > fallback (99)` resolves both ambiguous cases consistently regardless of keyword order without adding any false positives, while still missing paraphrases (`assist`, `compute`).
3. **`expanded_priority`** (`12/13` = `92.3%`, `4` fallbacks, `0.1198 ms`):
   Expanding explicit keywords reduces unnecessary fallbacks and catches `"assist"` and `"compute"`, at the direct precision trade-off of false-positively routing `"Does this browser support offline mode?"` to `support` due to English polysemy.

All measurements reflect deterministic local rule matches on a 13-case fixture only and make no claim about real-world AI model accuracy or production performance.
