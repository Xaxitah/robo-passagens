"""Conversa com o Telegram. O token vai no endereço: nenhum erro daqui pode mostrar o endereço."""
import html
import json
import re
import urllib.error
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
        except urllib.error.HTTPError as e:
            print(f"Telegram recusou {metodo}: código {e.code}")
            try:
                return json.loads(e.read())
            except Exception:
                return {}
        except Exception as e:
            print(f"Telegram não respondeu ({type(e).__name__})")
            return {}

    def enviar(self, texto: str) -> bool:
        mensagem = {"chat_id": self._conversa, "link_preview_options": {"is_disabled": True}}
        resposta = self._pedir("sendMessage", {**mensagem, "text": texto, "parse_mode": "HTML"})
        if "parse" in str(resposta.get("description")):  # formatação recusada: vai o texto puro, para não travar a fila
            resposta = self._pedir("sendMessage", {**mensagem, "text": html.unescape(re.sub(r"<[^>]+>", "", texto))})
        return bool(resposta.get("ok"))

    def comandos(self, lidos: list) -> tuple:
        """Comandos novos da conversa autorizada e os números de todos os recados recebidos.

        A numeração do Telegram pode recomeçar de um número menor depois de uma semana sem recados.
        Por isso o robô só ignora os números da última leva, sem comparar qual é maior.
        """
        recados = self._pedir("getUpdates", {"allowed_updates": ["message"]}).get("result") or []
        comandos = []
        for r in recados:
            mensagem = r.get("message") or {}
            texto = (mensagem.get("text") or "").strip()
            if (r["update_id"] not in lidos and texto.startswith("/")
                    and str((mensagem.get("chat") or {}).get("id")) == self._conversa):
                comandos.append(texto.split()[0].split("@")[0].lower())
        return comandos, [r["update_id"] for r in recados]

    def confirmar(self, lidos: list) -> None:
        """Diz ao Telegram que estes recados já foram tratados. Só depois de gravar o estado."""
        self._pedir("getUpdates", {"offset": max(lidos) + 1, "limit": 1, "allowed_updates": ["message"]})
