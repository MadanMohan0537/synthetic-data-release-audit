import unittest

from synthseal.studio import Constraint, constraint_fidelity_report


class ConstraintFidelityTests(unittest.TestCase):
    def setUp(self):
        self.rules=[
            Constraint("dates_ordered","start_day","<=",right_field="end_day"),
            Constraint("refund_within_amount","refund","<=",right_field="amount"),
        ]

    def test_seeded_impossible_relationships_are_caught(self):
        rows=[{"start_day":1,"end_day":4,"amount":100,"refund":10},
              {"start_day":8,"end_day":3,"amount":50,"refund":70}]
        report=constraint_fidelity_report(rows,self.rules)
        self.assertFalse(report["release_gate_passed"])
        self.assertEqual(1,report["violating_rows"])
        self.assertTrue(all(rule["violations"]==1 for rule in report["rules"]))

    def test_valid_rows_pass(self):
        rows=[{"start_day":1,"end_day":4,"amount":100,"refund":10}]
        self.assertTrue(constraint_fidelity_report(rows,self.rules)["release_gate_passed"])

    def test_denominators_and_sample_limit_are_reported(self):
        rows=[{"start_day":4,"end_day":1,"amount":1,"refund":0} for _ in range(6)]
        report=constraint_fidelity_report(rows,self.rules,sample_limit=2)
        rule=report["rules"][0]
        self.assertEqual(6,rule["rows_checked"])
        self.assertEqual(6,rule["violations"])
        self.assertEqual([0,1],rule["failed_row_indices"])

    def test_missing_field_is_a_violation(self):
        report=constraint_fidelity_report([{"start_day":1}],self.rules)
        self.assertEqual(1,report["violating_rows"])
        self.assertEqual([0],report["rules"][0]["missing_field_row_indices"])

    def test_constant_and_scaled_constraints(self):
        rules=[Constraint("adult","age",">=",right_value=18),
               Constraint("amount_covers_double_fee","amount",">=",right_field="fee",multiplier=2)]
        report=constraint_fidelity_report([{"age":21,"amount":20,"fee":10}],rules)
        self.assertTrue(report["release_gate_passed"])

    def test_constraint_definition_is_validated(self):
        with self.assertRaises(ValueError): Constraint("bad","x","?",right_value=1)
        with self.assertRaises(ValueError): Constraint("bad","x","<=")
        with self.assertRaises(ValueError): Constraint("bad","x","<=",right_field="y",right_value=1)

    def test_report_inputs_are_validated(self):
        with self.assertRaises(ValueError): constraint_fidelity_report([],self.rules)
        with self.assertRaises(ValueError): constraint_fidelity_report([{"x":1}],[])
        duplicate=[Constraint("same","x","<=",right_value=1),Constraint("same","x",">=",right_value=0)]
        with self.assertRaises(ValueError): constraint_fidelity_report([{"x":1}],duplicate)


if __name__ == "__main__":
    unittest.main()
