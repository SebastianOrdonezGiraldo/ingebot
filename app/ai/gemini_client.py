from __future__ import annotations

import os
from pathlib import Path

import requests


class GeminiClient:
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    FALLBACK_MODELS = ("gemini-2.5-flash", "gemini-2.0-flash", "gemini-flash-latest")

    def __init__(self, model: str = "gemini-2.5-flash"):
        self.model = model
        self.api_key = self._get_api_key()
        if not self.api_key:
            raise RuntimeError(
                "GEMINI_API_KEY no esta configurada. Definela en variables de entorno o en .env"
            )

    def generate_answer(self, question: str, evidence: list[dict]) -> str:
        prompt = self._build_prompt(question=question, evidence=evidence)
        try:
            data = self._call_generate(prompt, self.model)
            if data is None:
                for fallback_model in self.FALLBACK_MODELS:
                    if fallback_model == self.model:
                        continue
                    data = self._call_generate(prompt, fallback_model)
                    if data is not None:
                        break
            if data is None:
                return "No se pudo generar respuesta en este momento. Intenta nuevamente."

            candidates = data.get("candidates") or []
            if not candidates:
                return "No hay informacion disponible"

            parts = candidates[0].get("content", {}).get("parts", [])
            texts = [p.get("text", "") for p in parts if isinstance(p, dict)]
            answer = "\n".join(t for t in texts if t).strip()
            return answer or "No hay informacion disponible"

        except requests.RequestException:
            return "No se pudo generar respuesta en este momento. Intenta nuevamente."
        except (ValueError, KeyError, TypeError):
            return "No se pudo procesar la respuesta del modelo en este momento."

    def _call_generate(self, prompt: str, model: str) -> dict | None:
        url = self.BASE_URL.format(model=model)
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                    ]
                }
            ]
        }
        response = requests.post(
            f"{url}?key={self.api_key}",
            json=payload,
            timeout=30,
        )
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return response.json()

    def _build_prompt(self, question: str, evidence: list[dict]) -> str:
        instruction = (
            "Eres IngeBot, un asistente universitario conversacional. "
            "Responde de forma breve, clara y amable. "
            "Usa primero la evidencia recuperada. "
            "No inventes datos ni procedimientos sensibles. "
            "Si la evidencia no alcanza, dilo con transparencia y haz una pregunta de aclaracion "
            "para continuar la conversacion (por ejemplo: si es Academico, Tramites o Soporte TI)."
        )

        evidence_lines: list[str] = []
        for idx, item in enumerate(evidence or [], start=1):
            source = str(item.get("source") or "desconocido")
            text = str(item.get("text") or "").strip()
            if not text:
                continue
            evidence_lines.append(f"{idx}. [source: {source}] {text}")

        evidence_block = "\n".join(evidence_lines)
        if len(evidence_block) > 4000:
            evidence_block = evidence_block[:4000]

        return (
            f"{instruction}\n\n"
            f"Pregunta: {question.strip()}\n\n"
            f"Evidencia:\n{evidence_block if evidence_block else 'No hay evidencia recuperada.'}"
        )

    def _get_api_key(self) -> str | None:
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key:
            return api_key.strip()

        env_path = Path.cwd() / ".env"
        if not env_path.exists():
            return None

        try:
            for raw_line in env_path.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                if key.strip() == "GEMINI_API_KEY":
                    return value.strip().strip('"').strip("'")
        except OSError:
            return None

        return None
