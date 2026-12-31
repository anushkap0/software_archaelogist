from collections import Counter
from itertools import combinations

MAX_FILES_PER_COMMIT, MIN_SHARED = 30, 2

def cochange(commits: list[set[str]]) -> list[tuple[str, str, int, float]]:
    """Jaccard score = shared / (changes_a + changes_b - shared). Bulk commits are ignored."""
    single, pairs = Counter(), Counter()
    for files in commits:
        if len(files) > MAX_FILES_PER_COMMIT:
            continue
        single.update(files)
        pairs.update(combinations(sorted(files), 2))
    return [(a, b, n, round(n / (single[a] + single[b] - n), 4)) for (a, b), n in pairs.items() if n >= MIN_SHARED]
