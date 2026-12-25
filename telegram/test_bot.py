import os
import unittest
from unittest.mock import patch

os.environ["TELEGRAM_ALLOWED_CHAT_IDS"] = "123"
import bot


class BotTest(unittest.TestCase):
    def test_whitelist_and_id(self):
        state = {"subscriptions": {}}
        self.assertIn("未授權", bot.handle_text(999, "/status", state))
        self.assertIn("999", bot.handle_text(999, "/id", state))

    def test_format_status(self):
        text = bot.format_status({"updated_at": "2026-12-25T00:00:00Z", "districts": [{
            "name": "中壢區", "rainfall": {"1": {"mm": 20, "alert": True}},
            "inundation": {"0": {"area_km2": 0.5}}}]})
        self.assertIn("中壢區", text)
        self.assertIn("⚠️", text)
    def test_push_only_new(self):
        state = {"subscriptions": {"123": {"keyword": "", "seen_ids": ["old"]}}}
        items = [
            {"id": "old", "title": "舊項目", "body": "舊項目內容"},
            {"id": "new", "title": "新項目", "body": "新項目內容"},
        ]
        with patch.object(bot, "fetch_items", return_value=items), \
             patch.object(bot, "save_state"):
            messages = bot.new_push_messages(state)
        self.assertEqual(len(messages), 1)
        self.assertIn("新項目內容", messages[0][1])
        self.assertEqual(state["subscriptions"]["123"]["seen_ids"], ["old", "new"])


if __name__ == "__main__":
    unittest.main()
