import asyncio
import logging
from typing import Any

from google import genai
from google.genai import types

from app.prompts import FALLBACK_MESSAGE, build_prompt


logger = logging.getLogger(__name__)


TECHNICAL_ERROR_MESSAGE = (
    "Извините, сейчас я не могу обработать запрос из-за технической ошибки. "
    "Попробуйте позже или свяжитесь с компанией напрямую:\n\n"
    "Телефон: +7 (777) 292-84-01\n"
    "Email: info@centr-krasok.kz\n\n"
    "Кешіріңіз, қазір техникалық қатеге байланысты сұрауыңызды өңдей алмаймын. "
    "Кейінірек қайталап көріңіз немесе компаниямен тікелей байланысыңыз:\n\n"
    "Телефон: +7 (777) 292-84-01\n"
    "Email: info@centr-krasok.kz"
)


QUOTA_ERROR_MESSAGE = (
    "Сейчас AI-сервис временно недоступен из-за лимита запросов. "
    "Попробуйте позже или свяжитесь с компанией напрямую:\n\n"
    "Телефон: +7 (777) 292-84-01\n"
    "Email: info@centr-krasok.kz\n\n"
    "Қазір AI-сервис сұраулар лимитіне байланысты уақытша қолжетімсіз. "
    "Кейінірек қайталап көріңіз немесе компаниямен тікелей байланысыңыз:\n\n"
    "Телефон: +7 (777) 292-84-01\n"
    "Email: info@centr-krasok.kz"
)


BAD_RESPONSE_FRAGMENTS = [
    "is triggered",
    "the question is",
    "вопрос пользователя:",
    "контекст диалога:",
    "правило сработало",
    "system prompt",
]


class GeminiClient:
    def __init__(self, api_key: str, model_name: str):
        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name

    async def ask(
        self,
        company_knowledge: str,
        conversation_context: str,
        user_question: str,
    ) -> str:
        prompt = build_prompt(
            company_knowledge=company_knowledge,
            conversation_context=conversation_context,
            user_question=user_question,
        )

        try:
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.0,
                    top_p=0.8,
                    top_k=40,
                    max_output_tokens=1000,
                ),
            )

            answer = self._extract_text(response)

            if not answer:
                logger.warning("Gemini returned empty text response")
                return FALLBACK_MESSAGE

            answer = answer.strip()

            if not answer:
                return FALLBACK_MESSAGE

            if self._is_bad_response(answer):
                logger.warning("Bad model response detected: %s", answer)
                return FALLBACK_MESSAGE

            return answer

        except Exception as exc:
            error_text = str(exc)

            if self._is_quota_error(error_text):
                logger.warning("Gemini quota exceeded: %s", exc)
                return QUOTA_ERROR_MESSAGE

            logger.exception("Gemini API error: %s", exc)
            return TECHNICAL_ERROR_MESSAGE

    @staticmethod
    def _extract_text(response: Any) -> str:
        text_parts: list[str] = []

        for candidate in getattr(response, "candidates", []) or []:
            content = getattr(candidate, "content", None)

            for part in getattr(content, "parts", []) or []:
                text = getattr(part, "text", None)

                if text:
                    text_parts.append(text)

        return "".join(text_parts).strip()

    @staticmethod
    def _is_bad_response(answer: str) -> bool:
        normalized_answer = answer.lower()

        return any(
            fragment.lower() in normalized_answer
            for fragment in BAD_RESPONSE_FRAGMENTS
        )

    @staticmethod
    def _is_quota_error(error_text: str) -> bool:
        normalized_error = error_text.lower()

        quota_fragments = [
            "429",
            "resource_exhausted",
            "quota",
            "too many requests",
            "rate limit",
        ]

        return any(fragment in normalized_error for fragment in quota_fragments)