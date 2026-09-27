import os
import subprocess
import sys
from pathlib import Path

import organizar_provas

REPO_RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_classificar_por_keywords_match():
    categoria, detalhe = organizar_provas.classificar_por_keywords(
        "", "Prova Banco de Dados SQL Oracle.pdf"
    )
    assert categoria == "🗄️ Banco de Dados"
    assert "palavras-chave" in detalhe


def test_classificar_por_keywords_sem_match_cai_em_outros():
    categoria, _ = organizar_provas.classificar_por_keywords("conteudo sem assunto", "zzz_top_secret.pdf")
    assert categoria == organizar_provas.PASTA_OUTROS


def test_classificar_por_keywords_escolhe_maior_pontuacao():
    texto = "redes tcp ip dhcp vpn firewall"
    categoria, _ = organizar_provas.classificar_por_keywords(texto, "prova.pdf")
    assert categoria == "📡 Redes e Infraestrutura"


def test_iniciar_gemini_sem_chave(monkeypatch):
    monkeypatch.setattr(organizar_provas, "GEMINI_API_KEY", "")
    assert organizar_provas.iniciar_gemini() is False


def test_gemini_api_key_via_variavel_de_ambiente(tmp_path):
    env = {**os.environ, "PYTHONPATH": REPO_RAIZ, "GEMINI_API_KEY": "chave-teste"}
    resultado = subprocess.run(
        [sys.executable, "-c", "import organizar_provas; print(organizar_provas.GEMINI_API_KEY)"],
        env=env, capture_output=True, text=True, check=True,
    )
    assert resultado.stdout.strip() == "chave-teste"


def _criar_pdf(caminho, conteudo=b"%PDF-1.4 fake"):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_bytes(conteudo)
    return str(caminho)


def test_processar_pdf_copia_e_classifica(monkeypatch, tmp_path):
    destino = tmp_path / "dest"
    monkeypatch.setattr(organizar_provas, "PASTA_DESTINO", str(destino))
    src = _criar_pdf(tmp_path / "src" / "Prova Banco de Dados SQL.pdf")

    status, categoria = organizar_provas.processar_pdf(src)

    assert status == "ok"
    assert categoria == "🗄️ Banco de Dados"
    copia = destino / "🗄️ Banco de Dados" / "Prova Banco de Dados SQL.pdf"
    assert copia.read_bytes() == b"%PDF-1.4 fake"
    assert os.path.exists(src)


def test_processar_pdf_dedup_preserva_todos(monkeypatch, tmp_path):
    destino = tmp_path / "dest"
    monkeypatch.setattr(organizar_provas, "PASTA_DESTINO", str(destino))
    fontes = [
        _criar_pdf(tmp_path / "src1" / "Prova Banco de Dados.pdf", b"CONTEUDO-1"),
        _criar_pdf(tmp_path / "src2" / "Prova Banco de Dados.pdf", b"CONTEUDO-2"),
        _criar_pdf(tmp_path / "src3" / "Prova Banco de Dados.pdf", b"CONTEUDO-3"),
    ]

    for src in fontes:
        status, _ = organizar_provas.processar_pdf(src)
        assert status == "ok"

    pasta = destino / "🗄️ Banco de Dados"
    assert (pasta / "Prova Banco de Dados.pdf").read_bytes() == b"CONTEUDO-1"
    assert (pasta / "Prova Banco de Dados_dup.pdf").read_bytes() == b"CONTEUDO-2"
    assert (pasta / "Prova Banco de Dados_dup2.pdf").read_bytes() == b"CONTEUDO-3"


def test_coletar_pdfs_recursivo(tmp_path):
    _criar_pdf(tmp_path / "a" / "um.pdf")
    _criar_pdf(tmp_path / "b" / "c" / "dois.pdf")
    _criar_pdf(tmp_path / "nao_pdf.txt", b"texto")

    pdfs = organizar_provas.coletar_pdfs(str(tmp_path))

    assert len(pdfs) == 2
    assert all(p.lower().endswith(".pdf") for p in pdfs)
