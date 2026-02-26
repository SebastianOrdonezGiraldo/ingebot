from __future__ import annotations

import re
import unicodedata


class KeywordRouter:
    def __init__(self, mapping: dict[str, str]):
        self._entries: list[tuple[str, str, bool]] = []
        for keyword, node_id in mapping.items():
            norm_keyword = self._normalize_text(keyword)
            if norm_keyword and node_id:
                is_phrase = " " in norm_keyword
                self._entries.append((norm_keyword, node_id, is_phrase))

    def match(self, user_text: str) -> str | None:
        text = self._normalize_text(user_text)
        if not text:
            return None

        tokens = set(text.split())
        padded_text = f" {text} "
        candidates: list[tuple[int, int, str]] = []

        for keyword, node_id, is_phrase in self._entries:
            matched = False
            if is_phrase:
                matched = f" {keyword} " in padded_text
            else:
                matched = keyword in tokens

            if matched:
                candidates.append((1 if is_phrase else 0, len(keyword), node_id))

        if not candidates:
            return None

        candidates.sort(reverse=True)
        return candidates[0][2]

    def _normalize_text(self, text: str) -> str:
        text = (text or "").lower().strip()
        text = unicodedata.normalize("NFKD", text)
        text = "".join(ch for ch in text if not unicodedata.combining(ch))
        text = re.sub(r"[^a-z0-9\s]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text


def build_default_mapping() -> dict[str, str]:
    return {
        "calendario": "a_acad_calendar",
        "horario": "a_acad_schedule",
        "horarios": "a_acad_schedule",
        "materias": "a_acad_subjects",
        "asignaturas": "a_acad_subjects",
        "matricula": "a_proc_enrollment",
        "matrícula": "a_proc_enrollment",
        "retiro": "a_proc_withdrawal",
        "cancelacion": "a_proc_withdrawal",
        "cancelación": "a_proc_withdrawal",
        "certificado": "a_proc_certificates",
        "constancia": "a_proc_certificates",
        "correo": "a_ti_email",
        "email": "a_ti_email",
        "wifi": "a_ti_wifi",
        "lms": "a_ti_lms",
        "aula virtual": "a_ti_lms",
        "campus virtual": "a_ti_lms",
    }
