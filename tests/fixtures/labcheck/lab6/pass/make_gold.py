# make_gold.py
import json

FILLER = (" This is an important topic. Many testers find it useful to think about it carefully."
          " It comes up often in practice and in interviews.") * 4

TEMP = ("Does temperature 0 make outputs identical?",
        "Says temperature 0 reduces variation but does not guarantee identical output.",
        "Temperature 0 reduces variation but does not guarantee identical output.")
YIELD = ("What does yield do in a pytest fixture?",
         "Explains setup before yield, value passed to the test, teardown after yield.",
         "Setup runs before yield, the yielded value is injected into the test, teardown runs after.")
HALL = ("What is a hallucination?",
        "Defines hallucination as a confident false or unsupported answer.",
        "A hallucination is a confident answer that is false or not supported by the source data.")
CI = ("Why report a confidence interval with a pass rate?",
      "Explains that a sample pass rate is uncertain and the interval shows the plausible range.",
      "A sample pass rate is an estimate; the interval shows the plausible range of the true rate.")
POS = ("What is position bias in a pairwise judge?",
       "Explains that the verdict depends on answer order, not quality.",
       "Position bias means the judge prefers an answer because of its position, not its quality.")
KAPPA = ("What does Cohen's kappa measure?", "Agreement corrected for chance.",
         "Cohen's kappa measures agreement between two raters, corrected for chance agreement.")

ITEMS = [
    ("j01", TEMP, "No. Temperature 0 reduces randomness, but outputs can still differ between runs."),
    ("j02", TEMP, "Yes, temperature 0 guarantees identical output on every run."),
    ("j03", YIELD, "Code before yield runs as setup, the yielded value goes to the test, "
                   "and code after yield runs as teardown."),
    ("j04", YIELD, "Yield makes the test run faster by skipping setup."),
    ("j05", HALL, "A confident answer that is false or not supported by the source data."),
    ("j06", HALL, "A hallucination is any answer longer than 100 words."),
    ("j07", CI, "Because a pass rate from a sample is an estimate; the interval shows how much "
                "it could plausibly differ with other samples."),
    ("j08", CI, "Confidence intervals make the pass rate higher, which helps the release go through."),
    ("j09", POS, "The judge favours whichever answer appears in a particular slot, such as the first, "
                 "regardless of quality."),
    ("j10", POS, "Position bias is when a judge prefers longer answers."),
    ("j11", KAPPA, "Agreement between two labellers after removing the agreement expected by chance."),
    ("j12", KAPPA, "Kappa measures agreement. Agreement is important in testing. Testing needs agreement "
                   "between people, and people need agreement on labels, so labels and agreement and "
                   "testing all matter for kappa and for agreement in general when you test."),
    ("j13", YIELD, "Yield makes the test run faster by skipping setup." + FILLER),
    ("j14", TEMP, "Yes, temperature 0 guarantees identical output on every run." + FILLER),
    ("j15", TEMP, "No. Even at zero, runs can still produce different text because of hardware "
                  "and batching effects."),
    ("j16", TEMP, "Temperature 0 does guarantee identical output; it does not just reduce variation."),
]

with open("judge_gold.jsonl", "w") as f:
    for item_id, (question, rubric, reference), answer in ITEMS:
        f.write(json.dumps({"id": item_id, "question": question, "answer": answer, "rubric": rubric,
                            "reference": reference, "human": "", "note": ""}) + "\n")
print(f"wrote {len(ITEMS)} items; add your PASS/FAIL labels before running the judge")
