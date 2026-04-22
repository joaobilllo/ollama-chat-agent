#!/usr/bin/env python3
"""Interface web simples para chat com Ollama + agente Python."""

from __future__ import annotations

import argparse

from flask import Flask, jsonify, render_template_string, request

from chat_ollama_agent import OllamaClient, PythonAgentChat


HTML_PAGE = """
<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Chat Ollama + Agente Python</title>
  <style>
    :root {
      --bg: #f6f4ee;
      --panel: #fffdf7;
      --ink: #1d1f21;
      --brand: #0f766e;
      --border: #d7d2c6;
      --muted: #656b73;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Avenir Next", "Segoe UI", sans-serif;
      color: var(--ink);
      background:
        radial-gradient(circle at 10% 20%, #fef6da 0%, transparent 40%),
        radial-gradient(circle at 90% 0%, #d9f5ee 0%, transparent 35%),
        var(--bg);
      min-height: 100vh;
      display: grid;
      place-items: center;
      padding: 18px;
    }
    .shell {
      width: min(860px, 100%);
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 18px;
      overflow: hidden;
      box-shadow: 0 14px 45px rgba(29, 31, 33, 0.12);
    }
    .header {
      padding: 18px 20px;
      border-bottom: 1px solid var(--border);
      background: linear-gradient(120deg, #fff6d6, #ebfff9);
    }
    .title { margin: 0; font-size: 1.12rem; }
    .subtitle { margin: 6px 0 0; color: var(--muted); font-size: 0.92rem; }
    .chat {
      height: min(62vh, 540px);
      overflow: auto;
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .bubble {
      max-width: 88%;
      padding: 12px 14px;
      border-radius: 14px;
      line-height: 1.4;
      white-space: pre-wrap;
      animation: rise .18s ease-out;
    }
    .user {
      align-self: flex-end;
      background: #e7f6f3;
      border: 1px solid #bdded8;
    }
    .assistant {
      align-self: flex-start;
      background: #fff;
      border: 1px solid var(--border);
    }
    .controls {
      display: flex;
      gap: 8px;
      border-top: 1px solid var(--border);
      padding: 12px;
    }
    .input {
      flex: 1;
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 12px;
      font: inherit;
      background: #fff;
    }
    .btn {
      border: none;
      border-radius: 12px;
      padding: 0 16px;
      font: inherit;
      font-weight: 600;
      color: #fff;
      background: var(--brand);
      cursor: pointer;
    }
    .btn:disabled { opacity: .6; cursor: not-allowed; }
    .status {
      padding: 0 14px 12px;
      color: var(--muted);
      font-size: .88rem;
      min-height: 1.3em;
    }
    @keyframes rise {
      from { opacity: 0; transform: translateY(6px); }
      to { opacity: 1; transform: translateY(0); }
    }
  </style>
</head>
<body>
  <main class="shell">
    <header class="header">
      <h1 class="title">Chat Ollama + Agente Python</h1>
      <p class="subtitle">Perguntas gerais usam Ollama. Calculo e horario usam ferramentas locais.</p>
    </header>

    <section id="chat" class="chat">
      <div class="bubble assistant">Escreva uma pergunta para comecar.</div>
    </section>

    <form id="chat-form" class="controls">
      <input id="question" class="input" placeholder="Ex.: Quanto e (25 * 7) + 13?" autocomplete="off" required />
      <button id="send" class="btn" type="submit">Enviar</button>
    </form>
    <div id="status" class="status"></div>
  </main>

  <script>
    const form = document.getElementById("chat-form");
    const input = document.getElementById("question");
    const statusEl = document.getElementById("status");
    const sendBtn = document.getElementById("send");
    const chat = document.getElementById("chat");

    function appendBubble(text, role) {
      const div = document.createElement("div");
      div.className = `bubble ${role}`;
      div.textContent = text;
      chat.appendChild(div);
      chat.scrollTop = chat.scrollHeight;
    }

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const question = input.value.trim();
      if (!question) return;

      appendBubble(question, "user");
      input.value = "";
      statusEl.textContent = "Consultando Ollama...";
      sendBtn.disabled = true;

      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question })
        });

        const data = await res.json();
        if (!res.ok) {
          appendBubble(`Erro: ${data.error || "Falha inesperada"}`, "assistant");
        } else {
          appendBubble(data.answer, "assistant");
        }
      } catch (err) {
        appendBubble(`Erro de conexao: ${String(err)}`, "assistant");
      } finally {
        statusEl.textContent = "";
        sendBtn.disabled = false;
        input.focus();
      }
    });
  </script>
</body>
</html>
"""


def create_app(host: str, model: str, max_steps: int) -> Flask:
    client = OllamaClient(host=host, model=model)
    agent = PythonAgentChat(client=client, max_steps=max_steps)

    app = Flask(__name__)

    @app.get("/")
    def index() -> str:
        return render_template_string(HTML_PAGE)

    @app.post("/api/chat")
    def chat() -> tuple[Any, int] | Any:
        data = request.get_json(silent=True) or {}
        question = str(data.get("question", "")).strip()
        if not question:
            return jsonify({"error": "Pergunta vazia."}), 400

        try:
            answer = agent.ask(question)
            return jsonify({"answer": answer})
        except RuntimeError as exc:
            return jsonify({"error": str(exc)}), 503
        except Exception as exc:  # pragma: no cover - fallback defensivo
            return jsonify({"error": f"Falha interna: {exc}"}), 500

    return app


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Interface web para chat Ollama")
    parser.add_argument("--host", default="http://127.0.0.1:11434", help="Host da API Ollama")
    parser.add_argument("--model", default="llama3.2:1b", help="Modelo local do Ollama")
    parser.add_argument("--max-steps", type=int, default=4, help="Maximo de passos do agente")
    parser.add_argument("--port", type=int, default=8000, help="Porta do servidor web")
    parser.add_argument("--bind", default="127.0.0.1", help="Endereco de bind do servidor web")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    app = create_app(host=args.host, model=args.model, max_steps=args.max_steps)
    app.run(host=args.bind, port=args.port, debug=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())