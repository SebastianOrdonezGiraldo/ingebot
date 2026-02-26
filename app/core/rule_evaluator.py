from __future__ import annotations

import re
import unicodedata
from typing import Callable


class RuleEvaluator:
    """Evaluador determinista de reglas booleanas para el árbol de decisiones."""

    _MACRO_KEYWORDS: dict[str, tuple[str, ...]] = {
        "ACADEMICO": (
            "academico",
            "materia",
            "materias",
            "asignatura",
            "asignaturas",
            "horario",
            "horarios",
            "laboratorio",
            "calendario",
            "semestre",
            "clases",
            "aula",
        ),
        "TRAMITES": (
            "tramite",
            "tramites",
            "matricula",
            "registro",
            "retiro",
            "cancelar",
            "cancelacion",
            "homologacion",
            "certificado",
            "certificados",
            "constancia",
            "constancias",
            "solicitud",
            "solicitudes",
        ),
        "TI": (
            "ti",
            "soporte",
            "correo",
            "email",
            "wifi",
            "wi fi",
            "red",
            "contrasena",
            "lms",
            "plataforma",
            "aula virtual",
            "campus virtual",
            "acceso",
            "moodle",
        ),
    }

    _RULE_KEYWORDS: dict[str, tuple[str, ...]] = {
        "mentionsCalendar": ("calendario", "fechas", "semestre"),
        "mentionsSchedule": (
            "horario",
            "horarios",
            "programacion",
            "turno",
        ),
        "mentionsSubjects": (
            "materia",
            "materias",
            "asignatura",
            "asignaturas",
            "prerrequisito",
            "prerequisito",
        ),
        "mentionsEnrollment": (
            "matricula",
            "inscripcion",
            "registrar",
            "registro",
        ),
        "mentionsWithdrawal": (
            "retiro",
            "cancelar",
            "cancelacion",
            "baja",
            "anular",
        ),
        "mentionsCertificates": (
            "certificado",
            "certificados",
            "constancia",
            "constancias",
        ),
        "mentionsEmail": ("correo", "email", "gmail", "outlook"),
        "mentionsLMS": (
            "lms",
            "aula virtual",
            "campus virtual",
            "plataforma",
            "moodle",
        ),
        "mentionsWifi": (
            "wifi",
            "wi fi",
            "red inalambrica",
            "eduroam",
        ),
    }

    _RULE_COMMANDS: dict[str, tuple[str, ...]] = {
        "isAcademic": ("/academico",),
        "isProcedure": ("/tramites", "/tramite"),
        "isITSupport": ("/ti", "/soporte"),
        "mentionsEnrollment": ("/matricula",),
        "mentionsWithdrawal": ("/retiro",),
        "mentionsCertificates": ("/certificados", "/constancia"),
        "mentionsEmail": ("/correo",),
        "mentionsLMS": ("/lms",),
        "mentionsWifi": ("/wifi",),
    }

    def __init__(self) -> None:
        self._handlers: dict[str, Callable[[str, dict], bool]] = {
            "isAcademic": self._is_academic,
            "isProcedure": self._is_procedure,
            "isITSupport": self._is_it_support,
        }
        for rule_name in self._RULE_KEYWORDS:
            self._handlers[rule_name] = self._build_mentions_handler(rule_name)

    def eval(self, rule_name: str, user_text: str, context: dict | None = None) -> bool:
        """Evalua una regla por nombre. Si no existe, retorna False."""
        handler = self._handlers.get(rule_name)
        if handler is None:
            return False

        normalized_text = self._normalize_text(user_text or "")
        safe_context = context or {}
        return bool(handler(normalized_text, safe_context))

    def _build_mentions_handler(self, rule_name: str) -> Callable[[str, dict], bool]:
        def _handler(text: str, context: dict) -> bool:
            if self._matches_command(rule_name, text):
                return True
            return self._contains_any(text, self._RULE_KEYWORDS.get(rule_name, ()))

        return _handler

    def _is_academic(self, text: str, context: dict) -> bool:
        topic = self._normalize_topic(context.get("topic"))
        if topic is not None:
            return topic == "ACADEMICO"
        if self._matches_command("isAcademic", text):
            return True
        return self._contains_any(text, self._MACRO_KEYWORDS["ACADEMICO"])

    def _is_procedure(self, text: str, context: dict) -> bool:
        topic = self._normalize_topic(context.get("topic"))
        if topic is not None:
            return topic == "TRAMITES"
        if self._matches_command("isProcedure", text):
            return True
        return self._contains_any(text, self._MACRO_KEYWORDS["TRAMITES"])

    def _is_it_support(self, text: str, context: dict) -> bool:
        topic = self._normalize_topic(context.get("topic"))
        if topic is not None:
            return topic == "TI"
        if self._matches_command("isITSupport", text):
            return True
        return self._contains_any(text, self._MACRO_KEYWORDS["TI"])

    def _matches_command(self, rule_name: str, text: str) -> bool:
        if not text.startswith("/"):
            return False

        command = text.split()[0]
        return command in self._RULE_COMMANDS.get(rule_name, ())

    def _contains_any(self, text: str, raw_keywords: tuple[str, ...]) -> bool:
        if not text:
            return False

        norm_keywords = [self._normalize_text(kw) for kw in raw_keywords if kw]
        token_keywords = {kw for kw in norm_keywords if " " not in kw}
        phrase_keywords = [kw for kw in norm_keywords if " " in kw]

        tokens = set(text.split())
        if token_keywords.intersection(tokens):
            return True

        padded_text = f" {text} "
        for phrase in phrase_keywords:
            if f" {phrase} " in padded_text:
                return True

        return False

    def _normalize_topic(self, topic: object) -> str | None:
        if not isinstance(topic, str) or not topic.strip():
            return None

        normalized = self._normalize_text(topic)
        if normalized in {"academico", "academic", "academia"}:
            return "ACADEMICO"
        if normalized in {"tramite", "tramites", "procedimiento", "procedimientos"}:
            return "TRAMITES"
        if normalized in {"ti", "it", "soporte", "soporte ti"}:
            return "TI"
        return None

    def _normalize_text(self, text: str) -> str:
        text = (text or "").lower().strip()

        # Convierte acentos a su forma base (ej: "matrícula" -> "matricula").
        text = unicodedata.normalize("NFKD", text)
        text = "".join(ch for ch in text if not unicodedata.combining(ch))

        # Conserva letras, numeros, slash y espacios; el resto se reemplaza por espacio.
        text = re.sub(r"[^a-z0-9/\s]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text
