"""HTTP client for talking to a local Ollama server."""

import httpx


class OllamaError(RuntimeError):
    """Raised when the local Ollama server is unreachable or returns an error."""


class OllamaClient:
    """Lightweight synchronous HTTP client for Ollama's local REST API."""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "llama3.2:3b",
        timeout: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        """Initialize the Ollama HTTP client."""
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self._transport = transport

    def _client(self, timeout: float | None = None) -> httpx.Client:
        """Create an httpx.Client configured with optional mock transport."""
        return httpx.Client(
            base_url=self.base_url,
            timeout=timeout if timeout is not None else self.timeout,
            transport=self._transport,
        )

    def is_available(self) -> bool:
        """Return True if the local Ollama server responds to /api/tags."""
        try:
            with self._client(timeout=min(self.timeout, 3.0)) as client:
                response = client.get("/api/tags")
                return response.status_code == 200
        except httpx.HTTPError:
            return False

    def generate(self, prompt: str, system: str | None = None) -> str:
        """Send a non-streaming generation request to Ollama /api/generate.

        Args:
            prompt: User prompt text.
            system: Optional system instruction.

        Returns:
            Generated text from the local model.

        Raises:
            OllamaError: If the request fails or returns an invalid payload.
        """
        payload: dict[str, object] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
        }
        if system:
            payload["system"] = system

        try:
            with self._client() as client:
                response = client.post("/api/generate", json=payload)
                response.raise_for_status()
                data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise OllamaError(f"Ollama request failed: {exc}") from exc

        text = data.get("response")
        if not isinstance(text, str) or not text.strip():
            raise OllamaError("Ollama returned an empty or invalid response.")
        return text.strip()
