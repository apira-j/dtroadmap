from llm_clients.gemini_client import GeminiClient as G

for m in ["gemini-3.6-flash", "gemini-3.5-flash", "gemini-4-argon", "gemini-3.8-flash"]:
    try:
        G(m).generate('Reply with JSON {"ok": true}')
        print(m, "-> OK")
    except Exception as e:
        print(m, "->", str(e)[:80])