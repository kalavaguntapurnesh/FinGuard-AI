"""Deterministic group-aware historical dataset splitting."""

from __future__ import annotations

import random
from collections import Counter, defaultdict
from collections.abc import Iterable


def group_aware_split(
    record_ids: Iterable[str],
    labels: Iterable[int],
    group_ids: Iterable[str],
    seed: int = 42,
    train_fraction: float = 0.70,
    validation_fraction: float = 0.15,
) -> dict[str, str]:
    ids = list(record_ids)
    label_values = list(labels)
    groups = list(group_ids)
    if not (len(ids) == len(label_values) == len(groups)):
        raise ValueError("Record, label and group arrays have incompatible lengths.")

    group_records: dict[str, list[int]] = defaultdict(list)
    for index, group_id in enumerate(groups):
        group_records[group_id].append(index)

    records = []
    for group_id, indexes in group_records.items():
        counts = Counter(label_values[index] for index in indexes)
        records.append((group_id, counts, len(indexes)))

    rng = random.Random(seed)
    rng.shuffle(records)
    target_train = len(ids) * train_fraction
    target_validation = len(ids) * validation_fraction
    train_count = validation_count = 0
    assignments: dict[str, str] = {}
    class_counts = {"train": Counter(), "validation": Counter(), "test": Counter()}
    group_counts = {"train": 0, "validation": 0, "test": 0}

    for group_id, counts, size in records:
        if train_count + size <= target_train or group_counts["train"] == 0:
            partition = "train"
        elif validation_count + size <= target_validation or validation_count == 0:
            partition = "validation"
        else:
            partition = "test"
        train_count += size if partition == "train" else 0
        validation_count += size if partition == "validation" else 0
        group_counts[partition] += 1
        class_counts[partition].update(counts)
        for index in group_records[group_id]:
            assignments[ids[index]] = partition

    for partition in ("train", "validation", "test"):
        if not all(class_counts[partition].get(label, 0) > 0 for label in (0, 1)):
            for missing_label in (0, 1):
                if class_counts[partition].get(missing_label, 0) > 0:
                    continue
                for source_group, source_indexes in group_records.items():
                    if assignments[ids[source_indexes[0]]] == partition:
                        continue
                    if any(label_values[index] == missing_label for index in source_indexes):
                        for index in source_indexes:
                            old_partition = assignments[ids[index]]
                            assignments[ids[index]] = partition
                            class_counts[old_partition].update(
                                {label_values[index]: -1}
                            )
                            class_counts[partition].update(
                                {label_values[index]: 1}
                            )
                        break
    for partition in ("train", "validation", "test"):
        if not all(class_counts[partition].get(label, 0) > 0 for label in (0, 1)):
            raise ValueError(f"Partition {partition} does not contain both classes.")
    return assignments
