import asyncio
import os
from datetime import datetime

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from dotenv import load_dotenv
from openai import AsyncOpenAI

from character import CHARACTER, build_system
from db import (
    get_user, save_message, get_history, reset_user,
    set_name, inactive_users,
)

load_dotenv()
bot = Bot(os.getenv("TELEGRAM_BOT_TOKEN"))
dp = Dispatcher()
llm = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
MODEL = os.getenv("MODEL", "gpt-4o-mini")


@dp.message(F.text == "/start")
async def cmd_start(m: Message):
    uid = m.from_user.id
    if m.from_user.first_name:
        set_name(uid, m.from_user.first_name)
    reply = await llm_reply(
        uid,
        "Путник только что появился впервые. Поприветствуй его по-своему — "
        "дерзко, игриво, с «darling». 1–2 предложения.",
    )
    await m.answer(reply)


@dp.message(F.text == "/forget")
async def cmd_forget(m: Message):
    reset_user(m.from_user.id)
    await m.answer(
        "*рожки дёрнулись*\n"
        "...Ладно. Сотрём. Но я всё равно вернусь, darling. Такие, как я, не исчезают."
    )


@dp.message(F.text)
async def on_message(m: Message):
    uid = m.from_user.id
    text = m.text.strip()

    user = get_user(uid)
    if not user["name"] and m.from_user.first_name:
        set_name(uid, m.from_user.first_name)

    save_message(uid, "user", text)
    answer = await llm_reply(uid, text)
    save_message(uid, "assistant", answer)
    await m.answer(answer)


async def llm_reply(uid: int, user_text: str) -> str:
    user = get_user(uid)
    history = get_history(uid)
    system = build_system(user, user_text)

    try:
        resp = await llm.chat.completions.create(
            model=MODEL,
            messages=[{"role": "system", "content": system}] + history,
            temperature=0.9,
            max_tokens=300,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        print("LLM error:", e)
        return "...Рожки заискрились. Подожди, darling. *ухмыльнулась*"


async def proactive_loop():
    while True:
        await asyncio.sleep(60 * 60)
        try:
            for u in inactive_users(hours=12):
                prompt = (
                    f"Путник {u['name'] or ''} давно не заходил. Напиши ему первой — "
                    f"дерзко, с «darling», делая вид, что тебе всё равно, но на самом "
                    f"деле ты ждала. 1–2 предложения."
                )
                try:
                    resp = await llm.chat.completions.create(
                        model=MODEL,
                        messages=[
                            {"role": "system", "content": CHARACTER},
                            {"role": "user", "content": prompt},
                        ],
                        temperature=0.9,
                        max_tokens=150,
                    )
                    text = resp.choices[0].message.content.strip()
                    save_message(u["id"], "assistant", text)
                    await bot.send_message(u["id"], text)
                    await asyncio.sleep(5)
                except Exception as e:
                    print("proactive send error:", e)
        except Exception as e:
            print("proactive loop error:", e)


async def main():
    asyncio.create_task(proactive_loop())
    print("Zero Two проснулась")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
