#!/usr/bin/env python3
"""Chat CLI com Ollama + agente Python com ferramentas locais."""

from __future__ import annotations

import argparse
import ast
import json
import operator
import re
import sys
from datetime import datetime
from typing import Any
from urllib import error, request


SYSTEM_PROMPT = (
    "Voce e um assistente util em Portugues (Brasil). "
    "Responda com clareza e objetividade."
)


class SafeCalculator:
    """Avaliador seguro para expressoes aritmeticas simples."""

    _bin_ops: dict[type, Any] = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }
    _unary_ops: dict[type, Any] = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    def eval(self, expression: str) -> str:
        try:
            parsed = ast.parse(expression, mode="eval")
            value = self._eval_node(parsed.body)
            if float(value).is_integer():
                return str(int(value))
            return str(value)
        except Exception as exc:
            return f"Erro no calculo: {exc}"

    def _eval_node(self, node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)

        if isinstance(node, ast.BinOp) and type(node.op) in self._bin_ops:
            left = self._eval_node(node.left)
            right = self._eval_node(node.right)
            return float(self._bin_ops[type(node.op)](left, right))

        if isinstance(node, ast.UnaryOp) and type(node.op) in self._unary_ops:
            operand = self._eval_node(node.operand)
            return float(self._unary_ops[type(node.op)](operand))

        raise ValueError("Expressao nao suportada")


class OllamaClient:
    def __init__(self, host: str, model: str) -> None:
        self.host = host.rstrip("/")
        self.model = model

    def chat(self, messages: list[dict[str, str]]) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
        }
        data = json.dumps(payload).encode("utf-8")
        req = request.Request(
            url=f"{self.host}/api/chat",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with request.urlopen(req, timeout=120) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except error.URLError as exc:
            raise RuntimeError(
                "Nao foi possivel conectar ao Ollama. Verifique se 'ollama serve' esta ativo."
            ) from exc

        content = body.get("message", {}).get("content", "")
        if not content:
            raise RuntimeError("Resposta vazia do Ollama.")
        return content


class PythonAgentChat:
    def __init__(self, client: OllamaClient, max_steps: int = 4) -> None:
        self.client = client
        self.max_steps = max_steps
        self.calculator = SafeCalculator()

    def _is_time_question(self, text: str) -> bool:
        lowered = text.lower()
        patterns = [
            r"que horas",
            r"horario",
            r"hora atual",
            r"data de hoje",
            r"dia de hoje",
        ]
        return any(re.search(pattern, lowered) for pattern in patterns)

    def _extract_math_expression(self, text: str) -> str | None:
        allowed_chars = set("0123456789+-*/().% ")
        candidate = "".join(ch for ch in text if ch in allowed_chars)
        candidate = candidate.strip()

        if not candidate:
            return None
        if not any(op in candidate for op in "+-*/%"):
            return None
        return candidate

    def _ask_ollama(self, user_text: str) -> str:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_text},
        ]
        raw = self.client.chat(messages)
        return self._normalize_text(raw)

    def _normalize_text(self, raw: str) -> str:
        text = raw.strip()
        try:
            decoded = json.loads(text)
        except json.JSONDecodeError:
            return text

        if isinstance(decoded, str):
            return decoded

        if isinstance(decoded, dict):
            for key in ("answer", "response", "text", "content"):
                value = decoded.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()

            if len(decoded) == 1:
                only_value = next(iter(decoded.values()))
                if isinstance(only_value, str) and only_value.strip():
                    return only_value.strip()

        return text

    def ask(self, user_question: str) -> str:
        if self._is_time_question(user_question):
            now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            return f"Agora e {now}."

        expr = self._extract_math_expression(user_question)
        if expr:
            result = self.calculator.eval(expr)
            return result

        return self._ask_ollama(user_question)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Chat Ollama com agente Python")
    parser.add_argument("--host", default="http://127.0.0.1:11434", help="Host da API Ollama")
    parser.add_argument("--model", default="llama3.2:1b", help="Modelo local do Ollama")
    parser.add_argument("--max-steps", type=int, default=4, help="Maximo de passos do agente")
    parser.add_argument("--ask", help="Executa uma unica pergunta e encerra")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    client = OllamaClient(host=args.host, model=args.model)
    agent = PythonAgentChat(client=client, max_steps=args.max_steps)

    if args.ask:
        try:
            print(agent.ask(args.ask))
            return 0
        except RuntimeError as exc:
            print(f"Erro: {exc}", file=sys.stderr)
            return 1

    print("Chat Ollama + Agente Python")
    print("Digite sua pergunta. Digite 'sair' para encerrar.")

    while True:
        try:
            question = input("Voce: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nEncerrando.")
            return 0

        if not question:
            continue

        if question.lower() in {"sair", "exit", "quit"}:
            print("Encerrando.")
            return 0

        try:
            answer = agent.ask(question)
            print(f"Assistente: {answer}")
        except RuntimeError as exc:
            print(f"Erro: {exc}", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())