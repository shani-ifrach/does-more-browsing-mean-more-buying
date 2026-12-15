"""Regression checks for invalid inputs and binomial boundary cases."""

import unittest

import numpy as np
import pandas as pd

from activity_purchase import assign_activity_groups
from duration_across_temporal_contexts import test_equal_rates as compare_temporal_rates
from duration_at_comparable_page_counts import compare_within_bands
from purchase_inference import (
    equal_purchase_probabilities, exact_binomial_interval, purchase_rate_difference,
    purchase_rate_interval,
)


class PurchaseInferenceTests(unittest.TestCase):
    def test_invalid_counts_raise_before_inference(self):
        for purchases, sessions in (
            ([None, 20], [100, 100]),
            ([np.nan, 20], [100, 100]),
            ([20, 20], [100, np.inf]),
            ([20, 20], [100, 0]),
            ([-1, 20], [100, 100]),
            ([101, 20], [100, 100]),
            ([10.5, 20], [100, 100]),
            (["10", "20"], [100, 100]),
            ([True, False], [100, 100]),
            ([10], [100, 100]),
            ([], []),
        ):
            with self.subTest(purchases=purchases, sessions=sessions):
                for method in (equal_purchase_probabilities, purchase_rate_interval, purchase_rate_difference):
                    with self.assertRaises(ValueError):
                        method(purchases, sessions)

    def test_glrt_accepts_boundary_cells_when_null_counts_support_calibration(self):
        result = equal_purchase_probabilities([0, 25], [25, 25])
        self.assertAlmostEqual(result["glrt_statistic"], 100 * np.log(2))
        self.assertEqual(result["degrees_of_freedom"], 1)
        for purchases in ([0, 0], [25, 25], [1, 2]):
            with self.subTest(purchases=purchases), self.assertRaises(ValueError):
                equal_purchase_probabilities(purchases, [25, 25])

    def test_interval_guards(self):
        for count in (0, 25):
            with self.subTest(count=count), self.assertRaises(ValueError):
                purchase_rate_interval(count, 25)
        for level in (0, 1, np.nan, np.inf, "0.95", [0.95]):
            with self.subTest(level=level), self.assertRaises(ValueError):
                purchase_rate_interval(20, 100, level)
        with self.assertRaises(ValueError):
            purchase_rate_difference([20, 20, 20], [100, 100, 100])
        with self.assertRaises(ValueError):
            equal_purchase_probabilities([20], [100])

    def test_exact_interval_handles_boundaries_and_rejects_invalid_counts(self):
        zero = exact_binomial_interval(0, 20)
        all_purchased = exact_binomial_interval(20, 20)
        self.assertEqual(zero.low, 0)
        self.assertEqual(all_purchased.high, 1)
        self.assertAlmostEqual(zero.high, 1 - 0.025 ** (1 / 20))
        self.assertAlmostEqual(all_purchased.low, 0.025 ** (1 / 20))
        for count in (0.5, -1, 21, np.nan, "2", [2]):
            with self.subTest(count=count), self.assertRaises(ValueError):
                exact_binomial_interval(count, 20)

    def test_group_boundaries_keep_ties_together(self):
        np.testing.assert_array_equal(assign_activity_groups([1, 2, 2, 3, 4], [2, 3]), [1, 1, 1, 2, 3])
        for cutoffs in ([], [1, 1], [2, 1], [1, np.nan], [np.inf], ["1"]):
            with self.subTest(cutoffs=cutoffs), self.assertRaises(ValueError):
                assign_activity_groups([1, 2], cutoffs)
        with self.assertRaises(ValueError):
            assign_activity_groups([1, np.nan], [2])

    def test_incomplete_stratified_tables_raise_instead_of_testing_fewer_quintiles(self):
        with self.assertRaises(ValueError):
            compare_temporal_rates(pd.DataFrame({"context": ["Weekday"], "duration_quintile": [1]}))
        with self.assertRaises(ValueError):
            compare_within_bands(pd.DataFrame({"page_band": ["1–7"], "duration_quintile": [1]}))
