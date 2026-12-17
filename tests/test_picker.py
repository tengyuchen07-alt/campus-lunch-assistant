import random
import unittest
from mcp_server import choose_lunch


class TestPicker(unittest.TestCase):

    def test_seed(self):

        candidates = ["R001", "R002", "R003"]

        rng1 = random.Random(42)
        rng2 = random.Random(42)

        result1 = choose_lunch(candidates, rng1)
        result2 = choose_lunch(candidates, rng2)

        self.assertEqual(result1, result2)

        print("固定隨機種子測試 - 通過")
        print("第一次結果：", result1)
        print("第二次結果：", result2)


if __name__ == "__main__":
    unittest.main()
