import asyncio
import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from health_check import health_check, post_init, post_shutdown


class TestHealthCheck(unittest.IsolatedAsyncioTestCase):
    async def test_local_polling_starts_no_task(self):
        app = SimpleNamespace(bot_data={})
        with patch.dict(os.environ, {}, clear=True):
            await post_init(app)
        self.assertNotIn("health_task", app.bot_data)

    async def test_render_task_starts_and_stops(self):
        app = SimpleNamespace(bot_data={})
        with patch.dict(os.environ, {
            "RENDER_EXTERNAL_URL": "https://example.onrender.com"
        }, clear=True):
            await post_init(app)
            task = app.bot_data["health_task"]
            await post_shutdown(app)
        self.assertTrue(task.cancelled())
        self.assertNotIn("health_task", app.bot_data)

    async def test_probe_waits_fourteen_minutes_and_uses_public_root(self):
        client = AsyncMock()
        client.get.return_value = Mock(status_code=404)
        manager = AsyncMock()
        manager.__aenter__.return_value = client
        # Simulate one interval, then cancellation; no actual HTTP request.
        with patch("health_check.httpx.AsyncClient", return_value=manager):
            with patch("health_check.asyncio.sleep", new_callable=AsyncMock) as sleep:
                sleep.side_effect = [None, asyncio.CancelledError()]
                with self.assertRaises(asyncio.CancelledError):
                    await health_check("https://example.onrender.com/")
                self.assertEqual(sleep.call_args_list[0].args, (840,))
        client.get.assert_awaited_once_with("https://example.onrender.com/")


if __name__ == "__main__":
    unittest.main()
