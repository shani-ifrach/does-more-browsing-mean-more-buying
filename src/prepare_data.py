"""Validate the source CSV and prepare the analysis samples and audit tables."""

import csv
import hashlib
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from statistics import mean, median, quantiles

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/raw/online_shoppers_intention.csv"
PROCESSED = ROOT / "data/processed"
TABLES = ROOT / "results/tables"

NEW = "New_Visitor"
RETURNING = "Returning_Visitor"
VISITOR_TYPES = (NEW, RETURNING, "Other")
PAGES = "ProductRelated"
DURATION = "ProductRelated_Duration"
ACTIVITY = (DURATION, PAGES)
ACTIVITY_UNITS = {DURATION: "seconds", PAGES: "page_visits"}
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "June", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
QUARTERS = ("Q1", "Q2", "Q3", "Q4")
QUARTER_BY_MONTH = {month: QUARTERS[index // 3] for index, month in enumerate(MONTHS)}
STUDY_COLUMNS = ("VisitorType", "Revenue", *ACTIVITY, "Month", "Weekend", "Calendar_Quarter")

COUNTS = ("Administrative", "Informational", PAGES)
CODES = ("OperatingSystems", "Browser", "Region", "TrafficType")
INTEGER_FIELDS = (*COUNTS, *CODES)
MEASUREMENTS = ("Administrative_Duration", "Informational_Duration", DURATION, "PageValues")
FRACTIONS = ("BounceRates", "ExitRates", "SpecialDay")
BOOLEAN_VALUES = {"FALSE": 0, "TRUE": 1}
CATEGORIES = {
    "Month": MONTHS,
    "VisitorType": VISITOR_TYPES,
    "Weekend": BOOLEAN_VALUES,
    "Revenue": BOOLEAN_VALUES,
}
EXPECTED_COLUMNS = (*INTEGER_FIELDS, *MEASUREMENTS, *FRACTIONS, *CATEGORIES)


def parse_value(column, value):
    if column in CATEGORIES:
        if value not in CATEGORIES[column]:
            raise ValueError("unexpected category")
        return BOOLEAN_VALUES[value] if column in ("Revenue", "Weekend") else value

    number = Decimal(value)
    if not number.is_finite() or number < 0:
        raise ValueError("expected a finite nonnegative value")
    if column in INTEGER_FIELDS and number != number.to_integral_value():
        raise ValueError("expected an integer")
    if column in FRACTIONS and number > 1:
        raise ValueError("expected a value in [0, 1]")
    return int(number) if column in INTEGER_FIELDS else number


def read_sessions():
    """Stop on invalid input so that no records are silently corrected or dropped."""
    with SOURCE.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        columns = reader.fieldnames or []
        if len(columns) != len(EXPECTED_COLUMNS) or set(columns) != set(EXPECTED_COLUMNS):
            raise ValueError("Source columns do not match the expected schema.")

        sessions = []
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Unexpected number of fields on line {reader.line_num}.")
            parsed = {}
            for column, value in row.items():
                if not value.strip():
                    raise ValueError(f"Missing {column} on line {reader.line_num}.")
                try:
                    parsed[column] = parse_value(column, value.strip())
                except (InvalidOperation, ValueError) as error:
                    raise ValueError(
                        f"Invalid {column} on line {reader.line_num}: {value!r}."
                    ) from error
            sessions.append(parsed)
    if len(sessions) < 2:
        raise ValueError("At least two sessions are required for the range audit.")
    return sessions


def write_table(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def write_sample(path, sessions):
    write_table(path, STUDY_COLUMNS, ([row[column] for column in STUDY_COLUMNS] for row in sessions))


def sample_profile(sessions):
    n = len(sessions)
    zero_both = sum(row[DURATION] == 0 and row[PAGES] == 0 for row in sessions)
    zero_time_with_pages = sum(row[DURATION] == 0 and row[PAGES] > 0 for row in sessions)
    positive_time_no_pages = sum(row[DURATION] > 0 and row[PAGES] == 0 for row in sessions)
    purchases = sum(row["Revenue"] for row in sessions)
    return (
        n, n - zero_both - zero_time_with_pages, zero_both + zero_time_with_pages,
        zero_both, zero_time_with_pages, positive_time_no_pages, purchases, n - purchases,
    )


def write_temporal_audit(sample_groups):
    periods = (
        ("Month", MONTHS),
        ("Calendar_Quarter", QUARTERS),
        ("Weekend", (0, 1)),
    )
    margins = []
    cross_tab = []
    for sample_name, visitor_type, rows in sample_groups:
        for period, levels in periods:
            groups = defaultdict(list)
            for row in rows:
                groups[row[period]].append(row)
            for level in levels:
                group = groups[level]
                total = len(group)
                purchases = sum(row["Revenue"] for row in group)
                share = total / len(rows) if rows else ""
                rate_pct = f"{100 * purchases / total:.6f}" if total else ""
                activity = ("", "", "", "")
                if period != "Month" and group:
                    durations = [row[DURATION] for row in group]
                    page_counts = [row[PAGES] for row in group]
                    activity = (f"{mean(durations) / 60:.6f}", f"{median(durations) / 60:.6f}",
                                f"{mean(page_counts):.6f}", f"{median(page_counts):.6f}")
                margins.append((sample_name, visitor_type, period, level, total, purchases,
                                total - purchases, share, rate_pct, *activity))

        outcomes = Counter((row["Calendar_Quarter"], row["Weekend"], row["Revenue"]) for row in rows)
        for quarter in QUARTERS:
            for weekend in (0, 1):
                metrics = temporal_counts(outcomes[quarter, weekend, 1],
                                          outcomes[quarter, weekend, 0], len(rows))
                cross_tab.append((sample_name, visitor_type, quarter, weekend, *metrics))

    measures = ("sessions", "purchases", "non_purchases", "session_share")
    write_table(TABLES / "temporal_sample_profile.csv",
                ("sample", "visitor_type", "period", "level", *measures, "purchase_rate_pct",
                 "mean_duration_minutes", "median_duration_minutes", "mean_page_visits",
                 "median_page_visits"), margins)
    write_table(TABLES / "quarter_by_weekend.csv",
                ("sample", "visitor_type", "calendar_quarter", "weekend", *measures, "purchase_rate"), cross_tab)


def temporal_counts(purchases, non_purchases, group_size):
    total = purchases + non_purchases
    return (total, purchases, non_purchases, total / group_size if group_size else "",
            purchases / total if total else "")


def write_audit(sample_groups, sessions):
    write_table(
        TABLES / "sample_flow.csv",
        ("sample", "visitor_type", "sessions", "positive_duration", "zero_duration",
         "zero_duration_zero_pages", "zero_duration_positive_pages",
         "positive_duration_zero_pages", "purchases", "non_purchases"),
        ((sample_name, visitor_type, *sample_profile(rows))
         for sample_name, visitor_type, rows in sample_groups),
    )

    # Matching all source fields identifies repeated profiles without identifying visitors.
    patterns = Counter(tuple(row[column] for column in EXPECTED_COLUMNS) for row in sessions)
    repeated = [count for count in patterns.values() if count > 1]
    with SOURCE.open("rb") as file:
        source_sha256 = hashlib.file_digest(file, "sha256").hexdigest()
    audit = [
        ("source_sha256", source_sha256),
        ("source_rows", len(sessions)),
        ("source_columns", len(EXPECTED_COLUMNS)),
        ("missing_cells", 0),
        ("invalid_cells", 0),
        ("repeated_full_row_patterns", len(repeated)),
        ("rows_in_repeated_patterns", sum(repeated)),
        ("additional_rows_after_first_match", sum(count - 1 for count in repeated)),
    ]
    write_table(TABLES / "data_quality.csv", ("check", "value"), audit)

    ranges = []
    for column in ACTIVITY:
        values = [Decimal(row[column]) for row in sessions]
        percentiles = quantiles(values, n=100, method="inclusive")
        q1, median, q3, p99 = (percentiles[p - 1] for p in (25, 50, 75, 99))
        upper_fence = q3 + 3 * (q3 - q1)
        ranges.append((
            column, ACTIVITY_UNITS[column], min(values),
            *(round(value, 6) for value in (q1, median, q3, p99)),
            max(values), round(upper_fence, 6),
            sum(value > upper_fence for value in values),
        ))
    write_table(
        TABLES / "activity_range_audit.csv",
        ("variable", "activity_unit", "minimum", "q1", "median", "q3", "p99", "maximum",
         "upper_outer_fence", "above_upper_outer_fence"),
        ranges,
    )


def main():
    sessions = read_sessions()
    comparison = [row for row in sessions if row["VisitorType"] in (NEW, RETURNING)]
    primary = [row for row in comparison if row[DURATION] > 0]
    if any(not any(row["VisitorType"] == group for row in primary) for group in (NEW, RETURNING)):
        raise ValueError("The primary sample must contain both visitor types.")

    for row in sessions:
        row["Calendar_Quarter"] = QUARTER_BY_MONTH[row["Month"]]

    sample_groups = []
    for sample_name, sample in (
        ("source", sessions),
        ("all_new_returning", comparison),
        ("positive_duration", primary),
    ):
        sample_groups.append((sample_name, "All", sample))
        groups = VISITOR_TYPES if sample_name == "source" else VISITOR_TYPES[:2]
        for group in groups:
            group_rows = [row for row in sample if row["VisitorType"] == group]
            sample_groups.append((sample_name, group, group_rows))

    write_audit(sample_groups, sessions)
    write_temporal_audit(sample_groups)
    write_sample(PROCESSED / "sessions_new_returning.csv", comparison)
    write_sample(PROCESSED / "sessions_positive_duration.csv", primary)
    print(f"Source: {len(sessions):,} | New and returning: {len(comparison):,} | Primary: {len(primary):,}")


if __name__ == "__main__":
    main()
