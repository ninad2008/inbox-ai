import re
import json
import urllib.request
import json as json_module
import logging

logger = logging.getLogger(__name__)


class OllamaClient:
    """Client for requesting generation from an Ollama-like local API.

    Tries models in order and falls back to the next model when a request or
    parsing failure happens. By default the order is: llama3 -> mistral -> ph3mini.
    """

    def __init__(self, base_url: str = "http://localhost:11434", models: list | None = None):
        self.base_url = base_url
        # Keep a list so we can try fallbacks in order
        self.models = models or ["llama3", "mistral", "ph3mini"]

    async def generate(self, prompt: str) -> dict:
        url = f"{self.base_url}/api/generate"

        # Try each model in order until one succeeds (network + valid JSON parse)
        last_exception = None
        for model in self.models:
            try:
                import urllib.request
                
                logger.debug("Requesting model %s at %s", model, url)
                request = urllib.request.Request(
                    url,
                    data=json_module.dumps({
                        "model": model,
                        "prompt": prompt,
                        "stream": False,
                        "format": "json",
                    }).encode('utf-8'),
                    headers={"Content-Type": "application/json"}
                )
                
                try:
                    with urllib.request.urlopen(request, timeout=60.0) as response:
                        response_data = json_module.loads(response.read().decode('utf-8'))
                        raw_response = response_data.get("response", "{}")

                        # --- STEP 1: CLEAN THE TEXT ---
                        clean_json = re.sub(r'^```json\s*', '', raw_response)
                        clean_json = re.sub(r'\s*```$', '', clean_json)
                        clean_json = clean_json.strip()

                        # --- STEP 2: REPAIR COMMON LLM MISTAKES ---
                        clean_json = re.sub(r',\s*([}\]])', r'\1', clean_json)
                        clean_json = clean_json.replace('\n', '\\n')

                        try:
                            parsed = json.loads(clean_json)
                            if isinstance(parsed, dict):
                                parsed.setdefault("model_used", model)
                            return parsed

                        except json.JSONDecodeError as e:
                            logger.warning(
                                "Parse failed for model %s: %s. Raw start: %s",
                                model,
                                e,
                                clean_json[:200],
                            )

                            # --- STEP 3: LAST DITCH EFFORT ---
                            try:
                                repaired = re.sub(r'(?<!\\)"', r'\\"', clean_json)
                                parsed = json.loads(repaired)
                                if isinstance(parsed, dict):
                                    parsed.setdefault("model_used", model)
                                logger.info("Successfully repaired JSON for model %s", model)
                                return parsed
                            except Exception:
                                logger.debug("Repair attempt failed for model %s", model)
                                last_exception = e
                
                except (urllib.error.URLError, urllib.error.HTTPError) as e:
                    logger.error("Connection error while contacting model %s: %s", model, e)
                    last_exception = e
                    continue

            except Exception as e:
                # Network/connection error for this model endpoint; try next
                logger.error("Connection error while contacting model %s: %s", model, e)
                last_exception = e
                continue

        # If we exhausted all models, return a helpful fallback object
        logger.error("All models failed. Returning Connection/Parsing fallback.")
        if isinstance(last_exception, (urllib.error.URLError, urllib.error.HTTPError)):
            return {
            "category": "ConnectionError",
            "urgency": 0,
            "summary": "Could not reach AI server for any model.",
            "suggested_reply": "",
            }

        return {
            "category": "ParsingError",
            "urgency": 0,
            "summary": "AI generated complex or invalid JSON for all fallback models.",
            "suggested_reply": "",
        }