# LLM provider options

The stack uses the **OpenAI API format** (POST `/v1/chat/completions` with `messages`). You are **not** locked to OpenAI the company — any provider that speaks that API works.

---

## AI options: pros & cons

| Provider | Models (examples) | How to use in this stack | Pros | Cons |
|----------|-------------------|---------------------------|------|------|
| **OpenAI** | GPT-4o, GPT-4o-mini, GPT-4 Turbo | `OPENAI_API_KEY` (default) | Strong quality, fast, great tool use and instruction-following; widely documented. | Cost can add up at scale; data sent to OpenAI; vendor lock-in if you rely on proprietary models. |
| **Anthropic (Claude)** | Claude 3.5 Sonnet, Claude 3 Opus, Claude 3 Haiku | `OPENROUTER_API_KEY` + `CRM_CHAT_MODEL=anthropic/claude-3.5-sonnet` (or direct API with code change) | Strong reasoning and long context; good safety controls; often great for nuanced writing. | No native support in this stack (use OpenRouter or add adapter); pricing varies by model. |
| **Google (Gemini)** | Gemini 1.5 Pro/Flash, Gemini 2.0 | `OPENROUTER_API_KEY` + e.g. `CRM_CHAT_MODEL=google/gemini-flash-1.5` | Fast and cheap (Flash); good for high-volume drafting; multimodal if you need it later. | Quality vs GPT-4/Claude can vary by task; native API differs (OpenRouter avoids that). |
| **Meta (Llama)** | Llama 3.1 8B/70B, Llama 3.2 | OpenRouter or Ollama / `OPENAI_BASE_URL` to local | Open weights; can run fully local; good balance of speed and quality at 70B. | Smaller models (8B) weaker for complex tasks; self-hosted = you manage infra. |
| **Mistral** | Mistral Large, Mixtral 8x22B | `OPENROUTER_API_KEY` or Mistral’s OpenAI-compatible endpoint | Strong open-ish models; good speed/price; European option. | Fewer models than OpenAI/Anthropic; less ecosystem tooling. |
| **OpenRouter** (gateway) | Any of the above + many more | `OPENROUTER_API_KEY` + pick model ID (e.g. `anthropic/claude-3.5-sonnet`) | One key, switch models by env var; no code changes; try Claude, Gemini, Llama, etc. easily. | Extra hop (latency); subject to OpenRouter’s availability and pricing markup. |
| **Ollama (local)** | Llama, Mistral, Gemma, etc. | `OPENAI_BASE_URL=http://localhost:11434/v1`, `OPENAI_API_KEY=ollama`, model name = e.g. `llama3.2` | Free; data stays on your machine; no vendor; good for dev and privacy. | Needs a capable machine; quality/speed depend on model size; you maintain the runtime. |
| **Azure OpenAI** | Same as OpenAI (GPT-4, etc.) | `OPENAI_BASE_URL` + `OPENAI_API_KEY` (Azure key) | Enterprise compliance, SLAs, private networking; same quality as OpenAI. | Tied to Azure; setup and billing are more involved. |
| **Groq** | Llama 3, Mixtral (hosted) | `OPENAI_BASE_URL` to Groq’s API + their key | Very low latency; good for real-time chat. | Fewer models; less flexibility for “best quality” tuning. |
| **Together / Fireworks** | Llama, Qwen, etc. | `OPENAI_BASE_URL` + provider key | OpenAI-compatible; many open models; often cheap. | Quality varies by model; smaller providers = less maturity. |

**Summary**

- **Best “different AI” with zero code change:** use **OpenRouter** and set `OPENROUTER_API_KEY` + a model like `anthropic/claude-3.5-sonnet` or `google/gemini-flash-1.5`.
- **Best for privacy / no vendor:** **Ollama** (local) with `OPENAI_BASE_URL` and a model you pull.
- **Best for enterprise:** **Azure OpenAI** or **OpenAI** with proper contracts.
- **Best for speed/cost on simple tasks:** **Google Gemini Flash** or **Groq** via OpenRouter or direct URL.

---

## Supported out of the box

| Option | Env vars | Used by | Notes |
|--------|----------|--------|--------|
| **OpenAI** | `OPENAI_API_KEY` | Email Drafter, Pipeline, CRM Chat | Default. Model: `EMAIL_DRAFTER_MODEL` / `CRM_CHAT_MODEL` (default `gpt-4o-mini`). |
| **OpenRouter** | `OPENROUTER_API_KEY` | Same | Single key, many models. Set model to e.g. `anthropic/claude-3.5-sonnet`, `google/gemini-flash-1.5`, `meta-llama/llama-3.1-70b-instruct`. [OpenRouter models](https://openrouter.ai/docs#models) |
| **Custom endpoint** | `OPENAI_API_KEY` + `OPENAI_BASE_URL` | Same | Any OpenAI-compatible server. See below. |

**Priority:** If `OPENROUTER_API_KEY` is set (and long enough), OpenRouter is used. Otherwise the app uses `OPENAI_API_KEY` and `OPENAI_BASE_URL` (default `https://api.openai.com/v1`).

## Using other providers

### OpenRouter (Claude, Gemini, Llama, Mistral, etc.)

1. Get a key: [openrouter.ai](https://openrouter.ai).
2. Set **only** `OPENROUTER_API_KEY` (no need for `OPENAI_API_KEY`).
3. Optionally set the model, e.g.  
   - `CRM_CHAT_MODEL=anthropic/claude-3.5-sonnet`  
   - `EMAIL_DRAFTER_MODEL=google/gemini-flash-1.5`

You can switch models by changing the env var; no code change.

### Ollama (local)

1. Run Ollama and pull a model: `ollama run llama3.2`.
2. Set:
   - `OPENAI_API_KEY=ollama` (Ollama often ignores the key)
   - `OPENAI_BASE_URL=http://localhost:11434/v1`
   - `CRM_CHAT_MODEL=llama3.2` or `EMAIL_DRAFTER_MODEL=llama3.2` (must match the model name in Ollama)

Use **either** OpenAI **or** OpenRouter for a given run; Ollama is used when you point `OPENAI_BASE_URL` at it and do **not** set `OPENROUTER_API_KEY`.

### Azure OpenAI

- Set `OPENAI_BASE_URL` to your Azure chat completions URL (e.g. `https://<resource>.openai.azure.com/openai/deployments/<deployment>/`) and `OPENAI_API_KEY` to your Azure key.
- Some Azure setups need a different URL shape; if you hit issues, we can add an `AZURE_*` path.

### Other OpenAI-compatible APIs

- **Together, Groq, Fireworks, Mistral (direct), etc.**  
  Set `OPENAI_BASE_URL` to the provider’s chat completions base URL and `OPENAI_API_KEY` to their key. Use the model name they document (e.g. `CRM_CHAT_MODEL`, `EMAIL_DRAFTER_MODEL`).

## Where each key is used

| Component | Keys checked | Model env |
|-----------|------------------|-----------|
| Email Drafter (MCP + pipeline) | `OPENROUTER_API_KEY` → else `OPENAI_API_KEY` | `EMAIL_DRAFTER_MODEL` |
| CRM Chat | Same | `CRM_CHAT_MODEL` |
| Pipeline | Same (for drafting) | Same as Email Drafter |

## Native Anthropic / Google (no OpenAI shape)

If you want **only** Anthropic or **only** Google with their native APIs (no OpenAI-compatible gateway), the code would need a small branch (e.g. `ANTHROPIC_API_KEY` + different request format). OpenRouter is the zero-code way to use Claude and Gemini today.
