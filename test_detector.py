"""Small regression checks for handover boundaries. Run with python -m unittest."""

import unittest
import pandas as pd
from src.handovers import detect_full_events


class DetectorTests(unittest.TestCase):
    def sample(self):
        return pd.DataFrame(
            dict(
                idx=[0, 1, 2],
                time=[0, 0.1, 0.2],
                period=1,
                team="A",
                attacker_id=1,
                attacker=23,
                defender_id=[3, 3, 4],
                defender=[9, 9, 20],
                coverage=[0.6, 0.2, 0.6],
            )
        )

    def test_gap(self):
        event = detect_full_events(self.sample()).iloc[0]
        self.assertEqual((event.Type, event.URT), ("Delayed", 0.1))

    def test_seamless(self):
        df = self.sample()
        df.loc[1, "coverage"] = 0.5
        event = detect_full_events(df).iloc[0]
        self.assertEqual((event.Type, event.URT), ("Seamless", 0))

    def test_recovery(self):
        df = self.sample()
        df.loc[2, ["defender_id", "defender"]] = [3, 9]
        self.assertEqual(detect_full_events(df).iloc[0].Type, "Recovery")

    def test_interruptions(self):
        for column, value in [("idx", 4), ("period", 2), ("time", 3), ("team", "B")]:
            df = self.sample()
            df.loc[2, column] = value
            self.assertTrue(detect_full_events(df).empty)
