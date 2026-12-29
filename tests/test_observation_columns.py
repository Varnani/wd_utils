from array import array
import unittest

from wd_utils.wd_containers import DCParameterContainer, LCParameterContainer
from wd_utils.wd_io import DCIO, LCIO


def fill_required_parameters(container):
    # Input serialization only: provide numeric placeholders for the unrelated
    # model parameters that a normal WD run would need.
    for parameter in container:
        if parameter.get() is None:
            parameter.set(parameter.definition.value_type(0))
    return container


class ObservationColumnTests(unittest.TestCase):
    def test_lc_eclipse_columns_must_match(self):
        for times, types in (([55000.5], [1, 2]), ([55000.5, 55001.5], [1])):
            with self.subTest(times=times, types=types):
                params = fill_required_parameters(LCParameterContainer())
                params.add_eclipse_times(times, types)
                with self.assertRaisesRegex(ValueError, "same length"):
                    LCIO(params).fill_for_etv()

    def test_dc_velocity_columns_must_match(self):
        for times, observations, weights in (
            ([55000.5], [1.0, 2.0], [1.0]),
            ([55000.5], [1.0], [1.0, 2.0]),
            ([55000.5, 55001.5], [1.0], [1.0]),
        ):
            with self.subTest(times=times, observations=observations, weights=weights):
                params = fill_required_parameters(DCParameterContainer())
                params.add_velocity_curve(1, 1.0, 1, 0.55, times, observations, weights)
                with self.assertRaisesRegex(ValueError, "same length"):
                    DCIO(params).fill_for_solution()

    def test_dc_eclipse_columns_must_match(self):
        params = fill_required_parameters(DCParameterContainer())
        params.add_eclipse_times(1.0, 1, [55000.5], [1], [1.0, 2.0])
        with self.assertRaisesRegex(ValueError, "same length"):
            DCIO(params).fill_for_solution()

    def test_dc_light_curve_columns_must_match(self):
        params = fill_required_parameters(DCParameterContainer())
        params.add_light_curve(
            iband=7, hla=1, cla=1, x1a=0, x2a=0, y1a=0, y2a=0,
            opsfa=0, sigma=1, ksd=1, el3a=0, noise=0, aextinc=0, calib=0,
            times=[55000.5], observations=[1.0, 2.0], weights=[1.0],
            wla=0.55, xunit=1, spha1=0.05, spha2=0.45, spha3=0.55, spha4=0.95,
        )
        with self.assertRaisesRegex(ValueError, "same length"):
            DCIO(params).fill_for_solution()

    def test_lc_iterators_must_match(self):
        params = fill_required_parameters(LCParameterContainer())
        params.add_eclipse_times(iter([55000.5]), iter([1, 2]))
        with self.assertRaisesRegex(ValueError, "same length"):
            LCIO(params).fill_for_etv()

    def test_lc_matching_iterators_still_work(self):
        params = fill_required_parameters(LCParameterContainer())
        params.add_eclipse_times(iter([55000.5, 55001.5]), iter([1, 2]))
        text = str(LCIO(params).fill_for_etv())
        self.assertEqual(text.split("150.\n")[1].splitlines(), [
            "       55000.5     1", "       55001.5     2", "-10000.", "9"
        ])

    def test_lc_empty_columns_still_work(self):
        params = fill_required_parameters(LCParameterContainer())
        params.add_eclipse_times([], [])
        self.assertEqual(str(LCIO(params).fill_for_etv()).split("150.\n")[1],
                         "-10000.\n9")

    def test_dc_empty_time_column_cannot_drop_observations(self):
        params = fill_required_parameters(DCParameterContainer())
        params.add_velocity_curve(1, 1.0, 1, 0.55, [], [1.0], [])
        with self.assertRaisesRegex(ValueError, "same length"):
            DCIO(params).fill_for_solution()

    def test_lc_eclipse_keeps_all_matching_rows(self):
        params = fill_required_parameters(LCParameterContainer())
        params.add_eclipse_times([55000.5, 55001.5], [1, 2])
        text = str(LCIO(params).fill_for_etv())
        self.assertEqual(text.split("150.\n")[1].splitlines(), [
            "       55000.5     1", "       55001.5     2", "-10000.", "9"
        ])

    def test_dc_velocity_keeps_all_matching_rows(self):
        params = fill_required_parameters(DCParameterContainer())
        params.add_velocity_curve(1, 1.0, 1, 0.55, array("d", [55000.5, 55001.5]),
                                  array("d", [1.0, 2.0]), array("d", [0.5, 0.25]))
        rows = str(DCIO(params).fill_for_solution()).split("150.\n")[1].splitlines()
        self.assertEqual(len(rows), 4)
        self.assertEqual([[float(row[:14]), float(row[14:25]), float(row[25:33])] for row in rows[:2]],
                         [[55000.5, 1.0, 0.5], [55001.5, 2.0, 0.25]])
        self.assertTrue(all(len(row) == 33 for row in rows[:2]))


    def test_dc_eclipse_keeps_all_matching_rows(self):
        params = fill_required_parameters(DCParameterContainer())
        params.add_eclipse_times(1.0, 1, [55000.5, 55001.5], [1, 2], [1.0, 0.5])
        rows = str(DCIO(params).fill_for_solution()).split("150.\n")[1].splitlines()
        self.assertEqual(len(rows), 4)
        self.assertEqual([[float(row[:14]), int(row[14:20]), float(row[20:33])] for row in rows[:2]],
                         [[55000.5, 1, 1.0], [55001.5, 2, 0.5]])
        self.assertTrue(all(len(row) == 33 for row in rows[:2]))


if __name__ == "__main__":
    unittest.main()
