"""Guarda as leituras e o estado do robô em JSON."""
import json
import os
from pathlib import Path


def estado_inicial() -> dict:
    return {"parado": False, "menor": None, "ultimo_comando": 0, "fila": [],
            "resumo_em": None, "teste_enviado": False}


def _ler(arquivo: Path, padrao):
    return json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else padrao


def escrever(arquivo: Path, conteudo) -> None:
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    provisorio = arquivo.with_suffix(".tmp")
    provisorio.write_text(json.dumps(conteudo, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(provisorio, arquivo)


def carregar(pasta: Path) -> tuple:
    return _ler(pasta / "historico.json", []), {**estado_inicial(), **_ler(pasta / "estado.json", {})}


def gravar(pasta: Path, leituras: list, estado: dict) -> None:
    escrever(pasta / "historico.json", leituras)
    escrever(pasta / "estado.json", estado)
