import unittest

from cold_chain_digital_twin import simulate


class ThermalRateTests(unittest.TestCase):
    def test_higher_thermal_rate_increases_warming_under_hot_ambient(self):
        ambient = [30.0] * 24
        slow = simulate(4.0, ambient, cooling_c_per_hour=1.0,
                        max_allowed_c=8.0, thermal_rate=0.1)
        fast = simulate(4.0, ambient, cooling_c_per_hour=1.0,
                        max_allowed_c=8.0, thermal_rate=0.4)
        self.assertGreater(fast.max_temperature_c, slow.max_temperature_c)
        self.assertGreaterEqual(fast.excursion_hours, slow.excursion_hours)

    def test_unstable_explicit_euler_parameter_product_is_rejected(self):
        with self.assertRaises(ValueError):
            simulate(4.0, [30.0], cooling_c_per_hour=1.0,
                     max_allowed_c=8.0, thermal_rate=5.0, dt_hours=0.25)


if __name__ == "__main__":
    unittest.main()
