# SPDX-License-Identifier: MIT
import copy
import importlib.util
from pathlib import Path
import unittest
ROOT = Path(__file__).resolve().parents[1]

def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / (name + '.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

G = load('n71_descriptor_scan_energy_gate')
OLD = load('n71_descriptor_scan_reserve_gate')

def samples(rc=750000, fcc=1250000, percent=60):
    return [dict(uptime_s=100 + 2*i, capacity=percent, current_now=-200000,
                 voltage_now=3950000, temp=330, charge_now=rc, charge_full=fcc,
                 health='Good', status='Discharging', udc='configured') for i in range(8)]

class EnergyGateTests(unittest.TestCase):
    def qualify(self, rows, reads=71, rollback=True):
        return G.qualify(rows, planned_reads=reads, native_rollback_verified=rollback)

    def test_exact_plan_three_windows_not_legacy_absolute_floor(self):
        rows = samples(); before = copy.deepcopy(rows)
        q = self.qualify(rows)
        self.assertEqual((q['planning_duration_s'], q['planning_charge_uAh'], q['minimum_absolute_RC_uAh']), (720, 200000, 600000))
        self.assertEqual(q['minimum_reserve_windows'], 3)
        self.assertEqual(rows, before)
        self.assertFalse(q['NAND_IO_authorized'] or q['charger_rearm_authorized'] or q['physical_endurance_qualified'])
        with self.assertRaises(ValueError):
            OLD.qualify(rows, planned_reads=71, native_rollback_verified=True)

    def test_exact_three_window_boundary_and_rounding(self):
        self.qualify(samples(600000, 1000000, 60))
        with self.assertRaises(ValueError): self.qualify(samples(599999, 1000000, 60))
        q = self.qualify(samples(950001, 1250000, 76), 127)
        self.assertEqual((q['planning_duration_s'], q['planning_charge_uAh']), (1140, 316667))
        with self.assertRaises(ValueError): self.qualify(samples(950000, 1250000, 76), 127)

    def test_every_supported_count_budgets_full_deadlines(self):
        for count in range(2, 128):
            q = self.qualify(samples(1000000, 1250000, 80), count)
            self.assertGreaterEqual(q['planning_duration_s'], 120 + 8*count)
            self.assertEqual(q['planning_duration_s'] % 60, 0)
            self.assertGreaterEqual(q['minimum_reserve_windows'], 3)
            self.assertGreaterEqual(q['planning_charge_uAh']*3600, 1000000*q['planning_duration_s'])

    def test_identity_schema_and_exact_rollback_are_mandatory(self):
        for count in [None, True, 1, 128, '71', 71.0]:
            with self.assertRaises(ValueError): self.qualify(samples(), count)
        for proof in [False, None, 1]:
            with self.assertRaises(ValueError): self.qualify(samples(), rollback=proof)
        for rows in [None, [], samples()[:7]]:
            with self.assertRaises(ValueError): self.qualify(rows)
        for field, value in [('capacity', True), ('charge_now', '750000'), ('voltage_now', float('nan')), ('uptime_s', True), ('uptime_s', float('inf'))]:
            rows=samples();rows[3][field]=value
            with self.subTest(field=field), self.assertRaises(ValueError): self.qualify(rows)

    def test_electrical_health_current_and_gauge_failures_still_refuse(self):
        for field, value in [('voltage_now', 3599999), ('voltage_now', 4100000), ('temp', 99), ('temp', 350), ('current_now', -500001), ('current_now', 500001), ('health', 'Unknown'), ('udc', 'not attached'), ('status', 'Unknown'), ('capacity', 49), ('capacity', 101), ('charge_now', 0), ('charge_full', 0), ('charge_full', 749999), ('charge_full', 1500000)]:
            rows=samples();rows[-1][field]=value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError): self.qualify(rows)
        rows=samples(750000, 1600000, 50)
        with self.assertRaises(ValueError): self.qualify(rows)

    def test_window_reordering_and_gauge_learning_inside_window_refuse(self):
        for field, value in [('uptime_s', 100), ('uptime_s', 200), ('charge_now', 744999), ('charge_full', 1251001)]:
            rows=samples();rows[-1][field]=value
            with self.subTest(field=field), self.assertRaises(ValueError): self.qualify(rows)

    def test_all_known_statuses_and_inclusive_measurement_edges(self):
        for status in ['Charging', 'Discharging', 'Full', 'Not charging']:
            rows=samples(750000, 1500000, 50)
            for row in rows: row.update(status=status, voltage_now=3600000, temp=100, current_now=-500000)
            self.assertEqual(self.qualify(rows)['minimum_percent'], 50)

if __name__ == '__main__': unittest.main()
