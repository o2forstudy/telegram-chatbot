import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from langchain_core.messages import AIMessage

from telegram_bot import handle_message, run_bot, start


class TestTelegramMode(unittest.TestCase):
    def test_local_polling(self):
        app = Mock()
        with patch.dict(os.environ, {}, clear=True):
            run_bot(app)
        app.run_polling.assert_called_once()
        app.run_webhook.assert_not_called()

    def test_render_webhook(self):
        app = Mock()
        with patch.dict(os.environ, {
            "RENDER": "true",
            "RENDER_EXTERNAL_URL": "https://example.onrender.com",
            "PORT": "10000",
            "TELEGRAM_WEBHOOK_SECRET": "example_secret",
        }, clear=True):
            run_bot(app)
        options = app.run_webhook.call_args.kwargs
        self.assertEqual(options["listen"], "0.0.0.0")
        self.assertEqual(options["port"], 10000)
        self.assertEqual(options["webhook_url"], "https://example.onrender.com/telegram")
        self.assertEqual(options["secret_token"], "example_secret")
        app.run_polling.assert_not_called()

    def test_refuses_webhook_without_secret(self):
        app = Mock()
        with patch.dict(os.environ, {
            "RENDER_EXTERNAL_URL": "https://example.onrender.com",
        }, clear=True):
            with self.assertRaises(RuntimeError):
                run_bot(app)
        app.run_webhook.assert_not_called()


class TestTelegramAuthorization(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.graph = Mock()
        self.graph.invoke.return_value = {"messages": [AIMessage(content="Hello!")]}
        self.context = SimpleNamespace(bot_data={
            "authorized_user_id": 123,
            "chatbot": self.graph,
        })

    def update(self, user_id, chat_type="private", text="Hi"):
        return SimpleNamespace(
            effective_user=SimpleNamespace(id=user_id),
            effective_chat=SimpleNamespace(type=chat_type),
            effective_message=SimpleNamespace(text=text, reply_text=AsyncMock()),
        )

    async def test_authorized_message_reaches_graph(self):
        update = self.update(123)
        # Stub the executor for an entirely offline handler test.
        async def run_sync(func, *args, **kwargs):
            return func(*args, **kwargs)

        with patch("telegram_bot.asyncio.to_thread", side_effect=run_sync):
            await handle_message(update, self.context)
        self.graph.invoke.assert_called_once()
        self.assertEqual(
            self.graph.invoke.call_args.kwargs["config"]["configurable"]["thread_id"],
            "telegram:123",
        )
        update.effective_message.reply_text.assert_awaited_once_with("Hello!")

    async def test_unauthorized_user_is_ignored(self):
        update = self.update(456)
        await handle_message(update, self.context)
        self.graph.invoke.assert_not_called()
        update.effective_message.reply_text.assert_not_awaited()

    async def test_group_message_is_ignored(self):
        update = self.update(123, "group")
        await handle_message(update, self.context)
        self.graph.invoke.assert_not_called()

    async def test_authorized_start(self):
        update = self.update(123)
        await start(update, self.context)
        update.effective_message.reply_text.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
