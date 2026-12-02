"""Loopback-only model adapters. No cloud fallback or automatic model downloads."""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request


class ModelUnavailable(RuntimeError):
    def __init__(self, message, reason="unavailable"):
        super().__init__(message)
        self.reason = reason


CLAIMS_SCHEMA = {
    "type": "object", "properties": {
        "claims": {"type": "array", "minItems": 1, "maxItems": 3, "items": {
            "type": "object", "properties": {
                "claim": {"type": "string", "maxLength": 160},
                "reason": {"type": "string", "maxLength": 120},
                "verdict": {"type": "string", "enum": ["supported", "refuted", "insufficient"]},
                "source_ids": {"type": "array", "maxItems": 3, "items": {"type": "string"}},
                "missing": {"type": "array", "maxItems": 2, "items": {"type": "string", "maxLength": 80}},
                "question": {"type": "string", "maxLength": 100}},
            "required": ["claim", "verdict", "reason", "source_ids", "missing", "question"], "additionalProperties": False}}},
    "required": ["claims"], "additionalProperties": False}


class LocalModel:
    def __init__(self, backend="ollama", model=None, base_url=None, timeout=240):
        if backend not in ("ollama", "openai"):
            raise ValueError("僅支援 ollama / openai 本機服務")
        self.backend, self.model, self.timeout = backend, model or os.environ.get("LABORWIKI_MODEL", "qwen3:4b"), timeout
        self.base_url = (base_url or os.environ.get("LABORWIKI_MODEL_URL") or ("http://127.0.0.1:11434" if backend == "ollama" else "http://127.0.0.1:1234/v1")).rstrip("/")
        url = urllib.parse.urlparse(self.base_url)
        if url.scheme != "http" or url.hostname not in ("127.0.0.1", "localhost", "::1") or url.username or url.password or url.query or url.fragment:
            raise ValueError("模型端點只允許無帳密的本機 HTTP 位址")
        self.metrics = []

    def request(self, path, payload=None, timeout=None):
        request = urllib.request.Request(self.base_url + path, data=None if payload is None else json.dumps(payload, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=timeout or self.timeout) as r:
                return json.load(r)
        except (OSError, ValueError) as exc:
            raise ModelUnavailable(f"本機模型未就緒或回應失敗：{type(exc).__name__}。請先啟動服務並載入模型。") from exc

    def status(self):
        try:
            response = self.request("/api/tags" if self.backend == "ollama" else "/models", timeout=2)
            models = [x.get("name", x.get("id")) for x in response.get("models", response.get("data", []))]
            return {"connected": True, "models": models, "backend": self.backend, "model": self.model, "ready": self.model in models}
        except ModelUnavailable as exc:
            return {"connected": False, "ready": False, "models": [], "backend": self.backend, "model": self.model, "message": str(exc)}

    def chat(self, system, user, schema=None):
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        schema = schema or CLAIMS_SCHEMA
        if self.backend == "ollama":
            r = self.request("/api/chat", {"model": self.model, "messages": messages, "stream": False, "think": False, "format": schema, "options": {"temperature": 0, "seed": 42, "num_ctx": 8192, "num_predict": 1200}})
            content = r.get("message", {}).get("content", "")
            self.metrics.append({k: r.get(k) for k in ("eval_count", "prompt_eval_count", "total_duration", "done_reason", "prompt_eval_duration", "eval_duration")})
        else:
            r = self.request("/chat/completions", {"model": self.model, "messages": messages, "temperature": 0, "max_tokens": 1200, "response_format": {"type": "json_schema", "json_schema": {"name": "laborwiki", "strict": True, "schema": schema}}})
            content = r.get("choices", [{}])[0].get("message", {}).get("content", "")
            self.metrics.append(r.get("usage", {}))
        if self.backend == "ollama" and r.get("done_reason") == "length":
            raise ModelUnavailable("回答超過長度限制，未發布不完整的查證。請將問題分開查詢。", reason="output_limit")
        content = re.sub(r"<think>.*?</think>", "", content, flags=re.S).strip()
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content)
        try:
            result = json.loads(content)
            if not isinstance(result, dict):
                raise ValueError("JSON object required")
            return result
        except ValueError as exc:
            raise ModelUnavailable("模型未產生有效 JSON；請縮短輸入或換用較大模型。未將無效輸出當作判定。", reason="invalid_output") from exc
