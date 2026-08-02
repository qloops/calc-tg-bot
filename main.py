import html
import re
import asyncio
from typing import List, Final

from pyston import PystonClient, File
from pyrogram import Client, filters, idle
from pyrogram.handlers import MessageHandler
from pyrogram.types import Message
from pyrogram.enums import ParseMode

API_ID: Final[int] = None
API_HASH: Final[str] = None
ALLOWED_USERS: Final[List[int]] = [
    8330625845,
]

IGNORED_PATTERN_LIST: Final[List[str]] = [
    r"^\d+$",
    r"^\d+\.\d+$"
]
IGNORED_REGEX: Final[re.Pattern] = re.compile("|".join(IGNORED_PATTERN_LIST))

CODE_COMMAND1_PATTERN: Final[re.Pattern] = re.compile(r"(?s)^/(python|p|py)\s+(.+)", re.I)
CODE_COMMAND2_PATTERN: Final[re.Pattern] = re.compile(r"(?s)^/(code|run)\s(.+?)\s(.+)", re.I)


class InterpreterBot:
    def __init__(self, api_id: int, api_hash: str):
        self._pyro_client = Client("session", api_id=api_id, api_hash=api_hash)
        self._pyston_client = PystonClient()
        self._register_handlers()

    def _register_handlers(self):
        base_filters = filters.text & filters.user(ALLOWED_USERS)

        self._pyro_client.add_handler(MessageHandler(
            self._handle_python_code,
            filters.regex(CODE_COMMAND1_PATTERN) & base_filters
        ))
        self._pyro_client.add_handler(MessageHandler(
            self._handle_advanced_code,
            filters.regex(CODE_COMMAND2_PATTERN) & base_filters
        ))
        self._pyro_client.add_handler(MessageHandler(
            self._handle_languages,
            base_filters & filters.command(["get_lang", "lang"])
        ))
        self._pyro_client.add_handler(MessageHandler(
            self._handle_fast_eval,
            base_filters & ~filters.regex(CODE_COMMAND1_PATTERN)
        ))
    
    async def _exec_to_send_result(self, message: Message, code_name: str, code_text: str):
        output = await self._pyston_client.execute(code_name, [File(code_text)])
        reply_text = str(output).strip()

        try:
            if reply_text:
                reply_text = html.escape(reply_text)
                await self._pyro_client.send_message(message.chat.id, text=f"<code>{code_name}/output:</code>\n\n<code>{reply_text}</code>", parse_mode=ParseMode.DEFAULT)
            else:
                await message.reply(f"<code>{code_name}/output:\n\n</code>Empty =(</code> ")
        except Exception as e:
             try:
                 await message.reply(f"Error sending result: <code>{e}</code>")
             except Exception:
                 pass

    async def _handle_languages(self, client: Client, message: Message):
        lang_list = await self._pyston_client.languages()
        text = ", ".join([f"<code>{lang}</code>" for lang in lang_list])
        await message.reply(text)

    async def _handle_python_code(self, client: Client, message: Message):
        match = message.matches[0]
        code_text = match.group(2).strip()
        await self ._exec_to_send_result(message, "python", code_text)

    async def _handle_advanced_code(self, client: Client, message: Message):
        match = message.matches[0]
        code_name = match.group(2).strip()
        code_text = match.group(3).strip()

        await self ._exec_to_send_result(message, code_name, code_text)

    async def _handle_fast_eval(self, client: Client, message: Message):
        text = message.text or message.caption
        if not text or IGNORED_REGEX.search(text):
            return
    
        try:
            result = eval(text)
            await message.reply(str(result), quote=True)
        except Exception:
            pass

    async def run(self):
        await self._pyro_client.start()
        await idle()
        await self._pyro_client.stop()


async def main():
    bot = InterpreterBot(API_ID, API_HASH)
    await bot.run()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
