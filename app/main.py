import asyncio
import logging

from aiogram import Bot, Dispatcher, Router, F
from aiogram.enums import ChatAction
from aiogram.types import Message
from aiogram.filters import CommandStart

from app.config import get_config
from app.db import Database
from app.gemini_client import GeminiClient
from app.knowledge import load_company_knowledge


router = Router()

db: Database
gemini: GeminiClient
company_knowledge: str


def format_context(messages: list[tuple[str, str]]) -> str:
    if not messages:
        return "Контекста пока нет."

    lines = []

    for role, content in messages:
        role_name = "Пользователь" if role == "user" else "Ассистент"
        lines.append(f"{role_name}: {content}")

    return "\n".join(lines)


@router.message(CommandStart())
async def handle_start(message: Message) -> None:
    user = message.from_user

    if user is not None:
        await db.upsert_user(
            telegram_id=user.id,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name,
        )

    await message.answer(
        "Здравствуйте! Я AI-ассистент компании «Центр Красок #1».\n\n"
        "Вы можете задать мне вопрос о компании, товарах, услугах, доставке или контактах."
    )

@router.message(F.text)
async def handle_text_message(message: Message) -> None:
    user = message.from_user

    if user is None or message.text is None:
        return

    telegram_id = user.id
    user_question = message.text.strip()

    if not user_question:
        return

    await db.upsert_user(
        telegram_id=telegram_id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
    )

    await db.save_message(
        telegram_id=telegram_id,
        role="user",
        content=user_question,
    )

    await message.bot.send_chat_action(
        chat_id=message.chat.id,
        action=ChatAction.TYPING,
    )

    recent_messages = await db.get_recent_messages(
        telegram_id=telegram_id,
        limit=6,
    )

    conversation_context = format_context(list(recent_messages))

    answer = await gemini.ask(
        company_knowledge=company_knowledge,
        conversation_context=conversation_context,
        user_question=user_question,
    )

    await db.save_message(
        telegram_id=telegram_id,
        role="assistant",
        content=answer,
    )

    await message.answer(answer)


@router.message()
async def handle_non_text_message(message: Message) -> None:
    await message.answer(
        "Пожалуйста, напишите вопрос текстом. "
        "Я могу ответить на вопросы о компании «Центр Красок #1»."
    )


async def main() -> None:
    global db, gemini, company_knowledge

    logging.basicConfig(level=logging.INFO)

    config = get_config()

    db = Database(config.database_path)
    await db.init()

    company_knowledge = load_company_knowledge(config.company_knowledge_path)

    gemini = GeminiClient(
        api_key=config.gemini_api_key,
        model_name=config.gemini_model,
    )

    bot = Bot(token=config.bot_token)
    dp = Dispatcher()
    dp.include_router(router)

    logging.info("Bot started")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())