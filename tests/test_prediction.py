import unittest
from backend.prediction import fair_odds, count_outcomes, win_outcomes


class PredictionTests(unittest.TestCase):

    def test_poisson(self):
        outcomes, push = count_outcomes(4, 3.5)
        self.assertAlmostEqual(outcomes['over']['probability'], 0.56653, places=5)

    def test_odds(self):
        self.assertEqual(fair_odds(0.25), 300)
        self.assertEqual(fair_odds(0.75), -300)

    def test_moneyline(self):
        outcomes = win_outcomes(4, 4)
        self.assertAlmostEqual(outcomes['home']['probability'], 0.5)


if __name__ == '__main__':
    unittest.main()