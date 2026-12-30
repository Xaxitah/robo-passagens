"""Conversa com o Telegram. O token vai no endereço: nenhum erro daqui pode mostrar o endereço."""
import json
import urllib.request


class Telegram:
    def __init__(self, token: str, conversa: str):
        self._url = f"https://api.telegram.org/bot{token}/"
        self._conversa = str(conversa)

    def _pedir(self, metodo: str, dados: dict) -> dict:
        pedido = urllib.request.Request(self._url + metodo, json.dumps(dados).encode(),
                                        {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(pedido, timeout=30) as r:
                return json.loads(r.read())
        except Exception as e:
            print(f"Telegram não respondeu ({type(e).__name__})")
            return {}

    def enviar(self, texto: str) -> bool:
        return bool(self._pedir("sendMessage", {
            "chat_id": self._conversa, "text": texto, "parse_mode": "HTML",
            "link_preview_options": {"is_disabled": True}}).get("ok"))

    def comandos(self, depois_de: int) -> tuple:
        """Comandos novos da conversa autorizada e o número do último recado lido."""
        recados = self._pedir("getUpdates", {"offset": depois_de + 1, "allowed_updates": ["message"]}).get("result") or []
        comandos = []
        for r in recados:
            mensagem = r.get("message") or {}
            texto = (mensagem.get("text") or "").strip()
            if str((mensagem.get("chat") or {}).get("id")) == self._conversa and texto.startswith("/"):
                comandos.append(texto.split()[0].split("@")[0].lower())
        return comandos, max([depois_de, *(r["update_id"] for r in recados)])
