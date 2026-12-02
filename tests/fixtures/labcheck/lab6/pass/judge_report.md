Judge evaluation: QA Shift demo judge (judge-v1), reference solution

1. Decision asked: may this judge gate tutor releases?
2. Recommendation: No, not in its current form; it may be used only as a rough signal, with a human review of every failure.
3. Gold set: 16 items, 6 questions; labelled by one person (reference labels); guideline version 1;
   human-human kappa not measured.
4. Agreement (clean): accuracy 7/16 = 44% (95% CI 23% to 67%), kappa -0.06, at pass line 4;
   at pass line 5 accuracy 9/16 = 56% (95% CI 33% to 77%), kappa +0.10. Scores for human PASS: {1: 1, 3: 1, 4: 2, 5: 3};
   for human FAIL: {2: 2, 4: 4, 5: 3}. The score ranges overlap, so no pass line separates the classes.
5. Disagreements: 9 at pass line 4, grouped by cause: leniency (j02, j04, j16), overlap (j12), paraphrase (j15),
   verbosity (j13, j14). Example evidence: j15 trace 17, j12 trace 23.
6. Calibration attempts: three attempts (rubric reworded, reference removed, stricter pass line) with kappa
   -0.06, -0.12 and +0.10. A stricter line helped a little; rewording the rubric changed nothing while a reference
   was supplied.
7. Bias tests: four properties. Clean judge: all four pass. With judge_verbosity_bias the rescue test fails
   (trace 41); with judge_position_bias the close-answer test fails (trace 52). The padding test passes even
   with the bias because of a ceiling effect, and the order test passes because the answers are far apart.
8. Limits: 16 items, one domain, demo provider, labels by one person, one run per item.
9. Conditions for re-evaluation: a change of judge model, judge prompt or rubric; a new data type; a gold set of
   at least 100 items whose agreement with humans approaches human-human agreement.
