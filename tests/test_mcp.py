import unittest
from mcp_client import pick_lunch


class TestLunchPicker(unittest.IsolatedAsyncioTestCase):

    # 測試一：沒有候選餐廳
    async def test_empty(self):
        result = await pick_lunch([])

        self.assertEqual(result["status"], "empty")
        self.assertIsNone(result["picked_id"])

        print("測試一：空清單 - 通過")

    # 測試二：只有一家候選餐廳
    async def test_single(self):
        result = await pick_lunch(["R001"])

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["picked_id"], "R001")

        print("測試二：單一候選 - 通過")

    # 測試三：有多家候選餐廳
    async def test_multiple(self):
        candidates = ["R001", "R002", "R003"]

        for i in range(10):
            result = await pick_lunch(candidates)

            self.assertEqual(result["status"], "success")
            self.assertIn(result["picked_id"], candidates)

        print("測試三：多筆候選 - 通過")


if __name__ == "__main__":
    unittest.main()
