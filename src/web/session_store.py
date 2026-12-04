from dataclasses import dataclass, field
import secrets
import threading
import time


@dataclass
class UserSession:
    """Armazena no servidor os dados e a sessão HTTP autenticada de um usuário."""

    usuario: str
    senha: str
    http_session: object
    login_html: str | None = None
    login_url: str | None = None
    dados_sigaa: dict | None = None
    metrics: object | None = None
    last_accessed: float = field(default_factory=time.monotonic)


class UserSessionStore:
    """Repositório em memória isolado por usuário com expiração por inatividade."""

    def __init__(self, ttl_seconds=3600):
        self._ttl_seconds = ttl_seconds
        self._lock = threading.Lock()
        self._sessions = {}

    @staticmethod
    def _fechar_http_session(entry):
        if entry is not None and entry.http_session is not None:
            try:
                entry.http_session.close()
            except Exception:
                pass

    def _expurgar_expiradas(self, agora):
        expiradas = [
            sid
            for sid, entry in self._sessions.items()
            if (agora - entry.last_accessed) > self._ttl_seconds
        ]
        for sid in expiradas:
            entry = self._sessions.pop(sid, None)
            self._fechar_http_session(entry)

    def create(
        self,
        usuario,
        senha,
        http_session,
        login_html=None,
        login_url=None,
        metrics=None,
    ):
        """Cria uma nova sessão de usuário e retorna seu identificador opaco."""
        sid = secrets.token_urlsafe(32)
        agora = time.monotonic()
        entry = UserSession(
            usuario=usuario,
            senha=senha,
            http_session=http_session,
            login_html=login_html,
            login_url=login_url,
            metrics=metrics,
            last_accessed=agora,
        )
        with self._lock:
            self._expurgar_expiradas(agora)
            self._sessions[sid] = entry
        return sid

    def get(self, sid):
        """Recupera uma sessão ativa pelo identificador e renova seu timestamp."""
        if not sid:
            return None
        agora = time.monotonic()
        with self._lock:
            self._expurgar_expiradas(agora)
            entry = self._sessions.get(sid)
            if entry is not None:
                entry.last_accessed = agora
            return entry

    def delete(self, sid):
        """Remove a sessão do repositório e fecha a sessão HTTP associada."""
        if not sid:
            return
        with self._lock:
            entry = self._sessions.pop(sid, None)
        self._fechar_http_session(entry)

    def clear_all(self):
        """Encerra e remove todas as sessões armazenadas."""
        with self._lock:
            entries = list(self._sessions.values())
            self._sessions.clear()
        for entry in entries:
            self._fechar_http_session(entry)
