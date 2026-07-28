from __future__ import annotations

# Target locales Translator generates for - matches the actual locale files present
# in the real repo (not a generic example list). Excludes "en" (source/reference,
# nothing to translate into itself) and "la" (deterministic test locale, value = key,
# never AI-translated).
TARGET_LOCALES = (
    "ar-AE", "ar", "bg", "bn", "cs", "da", "de", "el", "es-MX", "es", "et", "fi",
    "fr", "hi", "hr", "hu", "id", "is", "it", "ja", "ka", "kl", "km-KH", "ko",
    "lt", "lv", "mh", "mk-MK", "ms", "nl", "no", "pl", "pt-BR", "pt", "ro", "ru",
    "sk", "sl", "sq", "sr", "sv", "th", "tr", "vi", "zh-CN", "zh-HK",
)

__all__ = ["TARGET_LOCALES"]
