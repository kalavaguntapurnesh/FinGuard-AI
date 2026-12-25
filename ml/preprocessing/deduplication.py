"""Exact and near-duplicate grouping using privacy-safe normalized text."""

from __future__ import annotations

import hashlib
from collections import defaultdict
from collections.abc import Iterable

from rapidfuzz import fuzz

from .text_normalization import normalize_for_deduplication


def text_hash(value: object) -> str:
    normalized = normalize_for_deduplication(value)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest() if normalized else ""


def exact_duplicate_groups(texts: Iterable[object]) -> tuple[dict[int, str], int]:
    groups: dict[str, list[int]] = defaultdict(list)
    for index, text in enumerate(texts):
        digest = text_hash(text)
        if digest:
            groups[digest].append(index)

    assignments: dict[int, str] = {}
    duplicate_rows = 0
    group_count = 0
    for members in groups.values():
        if len(members) > 1:
            duplicate_rows += len(members)
            group_count += 1
            group_id = f"exact-{hashlib.sha256(','.join(map(str, sorted(members))).encode()).hexdigest()[:12]}"
        else:
            group_id = f"single-{members[0]:08d}"
        for member in members:
            assignments[member] = group_id
    return assignments, duplicate_rows


def find_near_duplicate_groups(
    texts: Iterable[object],
    threshold: int = 92,
) -> tuple[dict[int, str], int]:
    """Create candidates through prefix, suffix and length blocks."""
    normalized = [normalize_for_deduplication(text) for text in texts]
    parent = list(range(len(normalized)))

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(left: int, right: int) -> None:
        left_root, right_root = find(left), find(right)
        if left_root != right_root:
            parent[right_root] = left_root

    candidate_pairs = near_duplicate_candidate_pairs(normalized)

    for left, right in candidate_pairs:
        if fuzz.ratio(normalized[left], normalized[right]) >= threshold:
            union(left, right)

    component_members: dict[int, list[int]] = defaultdict(list)
    for index in range(len(normalized)):
        if normalized[index]:
            component_members[find(index)].append(index)

    assignments: dict[int, str] = {}
    near_group_count = 0
    for root, members in component_members.items():
        if len(members) > 1:
            near_group_count += 1
            digest = hashlib.sha256(
                ",".join(str(member) for member in sorted(members)).encode("utf-8")
            ).hexdigest()[:12]
            group_id = f"near-{digest}"
        else:
            index = members[0]
            group_id = f"single-{index:08d}"
        for member in members:
            assignments[member] = group_id
    return assignments, near_group_count


def near_duplicate_candidate_pairs(texts: Iterable[object]) -> set[tuple[int, int]]:
    normalized = [normalize_for_deduplication(text) for text in texts]
    candidates: dict[tuple[str, object], set[int]] = defaultdict(set)
    gram_counts: dict[str, int] = defaultdict(int)
    text_grams: list[set[str]] = []
    for text in normalized:
        grams = {
            text[position:position + 4]
            for position in range(max(0, len(text) - 3))
        } if text else set()
        text_grams.append(grams)
        for gram in grams:
            gram_counts[gram] += 1

    for index, text in enumerate(normalized):
        if not text:
            continue
        length_bucket = len(text) // 50
        candidates[("prefix", (text[:20], length_bucket))].add(index)
        candidates[("suffix", (text[-20:], length_bucket))].add(index)
        rare_grams = sorted(text_grams[index], key=lambda gram: (gram_counts[gram], gram))[:3]
        for gram in rare_grams:
            candidates[("4gram", gram)].add(index)

    candidate_pairs: set[tuple[int, int]] = set()
    for members in candidates.values():
        ordered = sorted(members)
        for position, left in enumerate(ordered):
            for right in ordered[position + 1:]:
                if abs(len(normalized[left]) - len(normalized[right])) <= 60:
                    candidate_pairs.add((left, right))
    return candidate_pairs


def unified_duplicate_groups(
    texts: Iterable[object],
    threshold: int = 92,
) -> tuple[dict[int, str], dict[str, int]]:
    """Union exact and near relationships into a final connected component."""
    normalized = [normalize_for_deduplication(text) for text in texts]
    parent = list(range(len(normalized)))

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(left: int, right: int) -> None:
        left_root, right_root = find(left), find(right)
        if left_root != right_root:
            parent[right_root] = left_root

    exact_members: dict[str, list[int]] = defaultdict(list)
    for index, text in enumerate(normalized):
        if text:
            exact_members[hashlib.sha256(text.encode("utf-8")).hexdigest()].append(index)
    exact_duplicate_rows = 0
    for members in exact_members.values():
        if len(members) > 1:
            exact_duplicate_rows += len(members)
            for member in members[1:]:
                union(members[0], member)

    near_assignments, near_group_count = find_near_duplicate_groups(texts, threshold)
    near_members: dict[str, list[int]] = defaultdict(list)
    for index, group_id in near_assignments.items():
        near_members[group_id].append(index)
    for members in near_members.values():
        if len(members) > 1:
            for member in members[1:]:
                union(members[0], member)

    components: dict[int, list[int]] = defaultdict(list)
    for index in range(len(normalized)):
        components[find(index)].append(index)

    assignments: dict[int, str] = {}
    duplicate_components = 0
    for members in components.values():
        if len(members) > 1:
            duplicate_components += 1
            digest = hashlib.sha256(
                ",".join(str(member) for member in sorted(members)).encode("utf-8")
            ).hexdigest()[:12]
            group_id = f"duplicate-{digest}"
        else:
            group_id = f"single-{members[0]:08d}"
        for member in members:
            assignments[member] = group_id

    stats = {
        "exact_duplicate_rows": exact_duplicate_rows,
        "near_duplicate_groups": near_group_count,
        "duplicate_components": duplicate_components,
    }
    return assignments, stats
