# Evoluir ferramenta com adicao de um chat ollama + agente python

Este projeto entrega um chat de perguntas e respostas em terminal com o Ollama rodando por tras, mais um agente Python simples com ferramentas locais.

Agora tambem inclui uma interface web simples em Flask.

## O que foi configurado

- Ollama instalado no macOS.
- Servidor local do Ollama ativo em `http://127.0.0.1:11434`.
- Modelo local instalado: `llama3.2:1b`.

## Como usar

1. Suba o Ollama (se ainda nao estiver rodando):

```bash
ollama serve
```

2. Rode o chat:

```bash
python3 chat_ollama_agent.py
```

Ou rode a versao web:

```bash
python3 web_chat.py --port 8000
```

Depois abra no navegador:

```text
http://127.0.0.1:8000
```

Ou execute uma pergunta unica (bom para teste rapido):

```bash
python3 chat_ollama_agent.py --ask "Quanto e (25 * 7) + 13?"
```

3. No chat:

- Digite perguntas normais para o modelo responder.
- O agente pode usar ferramentas locais automaticamente para:
  - calcular expressoes matematicas.
  - informar data e hora atual.
- Para perguntas gerais, o Ollama responde por tras.
- Para calculo e horario, o agente Python usa ferramenta local para evitar alucinacao.
- Digite `sair` para encerrar.

## Exemplo rapido

```text
Voce: Quanto e (25 * 7) + 13?
Assistente: 188

Voce: Que horas sao agora?
Assistente: Agora e 22/04/2026 20:30:10.
```

## Parametros uteis

```bash
python3 chat_ollama_agent.py --model llama3.2:1b
python3 chat_ollama_agent.py --host http://127.0.0.1:11434
python3 chat_ollama_agent.py --max-steps 4
python3 chat_ollama_agent.py --ask "Que horas sao agora?"
python3 web_chat.py --model llama3.2:1b --host http://127.0.0.1:11434 --port 8000
```

## Dependencias Python

```bash
python3 -m pip install -r requirements.txt
```