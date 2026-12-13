"""OpenAI-compatible coaching over fixed OpenAI or loopback endpoints."""

from dataclasses import dataclass, field
import http.client
import ipaddress
import json
import os
import re
import threading
from urllib.parse import urlsplit

from agent_provider import ProviderError, RESPONSE_SCHEMA, prompt_parts, validate_response


DEFAULT_URL = "http://127.0.0.1:11434/v1"
MAX_RESPONSE = 2 * 1024 * 1024
_slots = threading.BoundedSemaphore(2)


@dataclass(frozen=True)
class _Endpoint:
    provider: str
    host: str
    port: int
    base: str
    model: str
    api_key: str = field(default="", repr=False)


def _configuration():
    model = os.getenv("REPO_LAB_LOCAL_MODEL", "").strip()
    if not model:
        raise ProviderError("Set REPO_LAB_LOCAL_MODEL to the model identifier served by your local endpoint.")
    value = os.getenv("REPO_LAB_LOCAL_URL", DEFAULT_URL)
    try:
        url = urlsplit(value)
        host = "127.0.0.1" if url.hostname == "localhost" else url.hostname
        if (url.scheme != "http" or not host or not ipaddress.ip_address(host).is_loopback or
                url.username is not None or url.password is not None or url.query or url.fragment or
                any(ord(char) < 33 for char in value)):
            raise ValueError
        return _Endpoint("local", host, url.port or 80, url.path.rstrip("/"), model)
    except ValueError as error:
        raise ProviderError("Set REPO_LAB_LOCAL_URL to a loopback HTTP API, for example " + DEFAULT_URL + ".") from error


def _settings_configuration(settings):
    if not isinstance(settings, dict) or settings.keys() - {"provider", "model", "apiKey"}:
        raise ValueError("Invalid AI provider settings.")
    provider = settings.get("provider")
    if provider not in ("openai", "ollama"):
        raise ValueError("Choose OpenAI or Ollama.")
    model = settings.get("model")
    if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,199}", model.strip()):
        raise ValueError("Enter a valid model identifier.")
    model = model.strip()
    api_key = settings.get("apiKey", "")
    if provider == "ollama":
        if api_key != "":
            raise ValueError("Ollama does not use an API key.")
        return _Endpoint("ollama", "127.0.0.1", 11434, "/v1", model)
    if not isinstance(api_key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{8,512}", api_key.strip()):
        raise ValueError("Enter a valid OpenAI API key.")
    api_key = api_key.strip()
    if api_key in model:
        raise ValueError("Enter the model identifier separately from the OpenAI API key.")
    return _Endpoint("openai", "api.openai.com", 443, "/v1", model, api_key)


def _request(config, path, timeout, payload=None):
    is_openai = config.provider == "openai"
    connection_type = http.client.HTTPSConnection if is_openai else http.client.HTTPConnection
    connection = connection_type(config.host, config.port, timeout=timeout)
    name = {"local": "local model server", "ollama": "local Ollama server", "openai": "OpenAI API"}[config.provider]
    try:
        method = "GET" if payload is None else "POST"
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        if is_openai:
            headers["Authorization"] = "Bearer " + config.api_key
        connection.request(method, config.base + path, body, headers)
        response = connection.getresponse()
        if response.status != 200:
            if is_openai and response.status in (401, 403):
                raise ProviderError("OpenAI denied access. Check the API key and its permissions.")
            raise ProviderError(f"The {name} returned HTTP {response.status}. Check its configuration.")
        raw = response.read(MAX_RESPONSE + 1)
        if len(raw) > MAX_RESPONSE:
            raise ProviderError("The model response exceeded 2 MiB. Try a smaller request.")
        return json.loads(raw)
    except TimeoutError:
        raise ProviderError(f"The {name} request timed out. Try again or use a smaller request.") from None
    except (OSError, http.client.HTTPException):
        raise ProviderError(f"The {name} could not be reached. Check the provider connection.") from None
    except (ValueError, RecursionError):
        raise ProviderError(f"The {name} returned an unreadable response.") from None
    finally:
        connection.close()


def _has_model(config):
    response = _request(config, "/models", timeout=5)
    models = response.get("data") if isinstance(response, dict) else None
    if not isinstance(models, list):
        raise ProviderError("The provider did not return a model list. Check its OpenAI-compatible API.")
    return any(isinstance(item, dict) and item.get("id") == config.model for item in models)


def check_settings(settings):
    config = _settings_configuration(settings)
    if not _has_model(config):
        raise ProviderError("The selected model is unavailable. Check its identifier and access.")
    return {"connected": True, "provider": config.provider, "model": config.model,
            "message": f"Connected to {config.model}."}


def provider_status():
    result = {"provider": "local", "model": os.getenv("REPO_LAB_LOCAL_MODEL", "").strip(), "connected": False}
    try:
        config = _configuration()
        result["connected"] = _has_model(config)
        result["message"] = (f"Connected to local model {config.model}." if result["connected"] else
                             f"Local model {config.model} is missing. Install it or check REPO_LAB_LOCAL_MODEL.")
    except ProviderError as error:
        result["message"] = str(error)
    return result


def respond(mode, question, files, active_file, last_test=None):
    return _respond(_configuration(), mode, question, files, active_file, last_test)


def respond_with_settings(settings, mode, question, files, active_file, last_test=None):
    return _respond(_settings_configuration(settings), mode, question, files, active_file, last_test)


def _respond(config, mode, question, files, active_file, last_test):
    system, snapshot = prompt_parts(mode, question, files, active_file, last_test)
    if config.api_key and config.api_key in snapshot:
        raise ValueError("Remove the OpenAI API key from the question or workspace before continuing.")
    if not _slots.acquire(blocking=False):
        raise ProviderError("The interview agent is busy. Retry after the current request completes.")
    try:
        response = _request(config, "/chat/completions", timeout=150, payload={
            "model": config.model,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": snapshot}],
            "stream": False,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "interview_response", "strict": True, "schema": RESPONSE_SCHEMA},
            },
        })
        try:
            raw = json.loads(response["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError, ValueError, RecursionError):
            raise ProviderError("The model returned an unreadable proposal. Check its structured-output support.") from None
        result = validate_response(mode, files, raw)
        if config.api_key and config.api_key in json.dumps(result, ensure_ascii=False):
            raise ProviderError("The model response contained sensitive data. Try again without secrets in the workspace.")
        return result
    finally:
        _slots.release()
