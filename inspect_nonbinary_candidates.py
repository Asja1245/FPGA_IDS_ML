from collections import Counter, defaultdict

targets = {
    line.strip()
    for line in open("binary_conflict_hashes.txt")
}

counts = defaultdict(Counter)

with open("ciciot_feature_hash_label_sorted.tsv") as f:
    for line in f:
        h, label = line.rstrip("\n").split("\t")
        if h in targets:
            counts[h][label] += 1

print("Candidate groups that are not mixed BENIGN/ATTACK:")

nonbinary = 0

for h in sorted(targets):
    c = counts[h]
    has_benign = "BENIGN" in c
    has_attack = any(label != "BENIGN" for label in c)

    if not (has_benign and has_attack):
        nonbinary += 1
        print(h, "records =", sum(c.values()), "labels =", dict(c))

print("\nNumber of non-binary candidates:", nonbinary)
