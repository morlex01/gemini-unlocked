# Gemini Unlocked

Use your Gemini API quota efficiently. Keep working locally with Gemma when the cloud is unavailable.

**Not a Gemini jailbreak or quota bypass.** Local Gemma is a separate open-weight model; it is not Gemini Pro. Google API quotas and billing still apply.

## Quick start

Requires Python 3.9+. For local inference, install [Ollama](https://ollama.com/download) and start it, then:

```sh
git clone https://github.com/morlex01/gemini-unlocked.git
cd gemini-unlocked
ollama pull gemma4:e4b
python gemini.py --local "Write a Python function to sort a list"
```

Use `python3` instead of `python` if needed. Model downloads can require several GB of disk and sufficient RAM. See [Gemma 4 tags](https://ollama.com/library/gemma4).

For cloud mode, create an API key in [Google AI Studio](https://aistudio.google.com/apikey), choose an available model from [the model list](https://ai.google.dev/gemini-api/docs/models), then set environment variables locally:

```sh
export GEMINI_API_KEY='your-key'
export GEMINI_MODEL='your-model-id'
python gemini.py "Write a short summary of photosynthesis" --max-tokens 512
python gemini.py "Write a short summary of photosynthesis" --fallback --cache
```

PowerShell equivalents: `$env:GEMINI_API_KEY = 'your-key'` and `$env:GEMINI_MODEL = 'your-model-id'`. Never commit your API key. Cloud requests may incur charges.

## Features in v0.1

- Text-only CLI with explicit cloud or local mode.
- Opt-in local fallback on HTTP 429 and 503 only. No retries or key rotation.
- Opt-in exact-prompt response cache for completed cloud responses; cache hits do not make API requests. Cached answers can be stale. Responses are stored unencrypted in `~/.gemini-quota-kit/cache`; avoid caching sensitive data and delete this folder to clear it.
- Configurable output token cap and provider/usage metadata on stderr.
- Standard library only.

Local mode uses loopback HTTP to an existing Ollama server. Use a downloaded local model, not a cloud model. Local and cloud answers can differ. Cloud prompts go to Google in cloud mode. This does not modify the Gemini website or subscription.

## Tests

```sh
python -m unittest discover -s tests -v
```

Tests mock the APIs. Live Gemini and Ollama calls require a valid key and a running local service respectively and have not been verified by these tests.

## Roadmap

Hardware-aware local model suggestions, interactive chat, batch processing, context optimization, and optional agent integrations.

## References

- [Gemini API rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)
- [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing)
- [Ollama](https://ollama.com/)
