from collections import Counter


def calculate_consistency(verdicts):
    counts = Counter(verdicts)

    majority_verdict, majority_count = counts.most_common(1)[0]
    agreement_rate = majority_count / len(verdicts)

    return majority_verdict, agreement_rate


# Proposal-stage demonstration only.
# These verdicts are illustrative and are NOT experimental results.
example_verdicts = ["TP", "TP", "FP", "TP", "TP"]

majority, agreement = calculate_consistency(example_verdicts)

print("Warning Classification Robustness - Proposal Demo")
print("-------------------------------------------------")
print("Illustrative repeated verdicts:", example_verdicts)
print("Majority verdict:", majority)
print(f"Agreement rate: {agreement:.0%}")

print("\nInterpretation:")
print(
    f"The classifier agreed with its majority decision in "
    f"{example_verdicts.count(majority)} out of {len(example_verdicts)} runs."
)