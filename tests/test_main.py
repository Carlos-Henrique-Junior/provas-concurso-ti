import os
import subprocess
import sys

import pytest
import requests

import main

REPO_RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class FakeResponse:
    def __init__(self, content=b"", content_type="application/pdf", status_code=200):
        self.headers = {"Content-Type": content_type}
        self._content = content
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            err = requests.HTTPError(f"{self.status_code} Error")
            err.response = self
            raise err

    def iter_content(self, chunk_size=None):
        yield self._content


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, stream=False, timeout=None):
        self.calls.append(url)
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def test_limpar_nome_remove_caracteres_invalidos():
    assert main.limpar_nome('Prova: <TI> 2024/2?') == "Prova TI 20242"


def test_limpar_nome_trunca_em_180():
    assert len(main.limpar_nome("a" * 500)) == 180


def test_classificar_prioriza_bonsucesso():
    pasta, _ = main.classificar("Prova Analista TI Hospital Federal Bonsucesso EBSERH 2024")
    assert pasta == "1_BONSUCESSO_EBSERH"


def test_classificar_sem_correspondencia_cai_em_outros():
    pasta, _ = main.classificar("Prova Xyz Concurso")
    assert pasta == main.PASTA_OUTROS


def test_resolver_url():
    base = "https://www.pciconcursos.com.br/provas/download/concurso-x"
    assert main.resolver_url("//cdn.site.com/a.pdf", base) == "https://cdn.site.com/a.pdf"
    assert main.resolver_url("/provas/a.pdf", base) == main.BASE_URL + "/provas/a.pdf"
    assert main.resolver_url("https://outro.site/a.pdf", base) == "https://outro.site/a.pdf"
    assert main.resolver_url("a.pdf", base) == "https://www.pciconcursos.com.br/provas/download/a.pdf"


def test_get_retry_tenta_ate_sucesso(monkeypatch):
    fake = FakeSession([requests.ConnectionError("boom"), requests.ConnectionError("boom"), FakeResponse()])
    monkeypatch.setattr(main, "session", fake)
    monkeypatch.setattr(main.time, "sleep", lambda s: None)

    r = main.get_retry("http://x")

    assert r is not None
    assert len(fake.calls) == 3


def test_get_retry_esgota_tentativas(monkeypatch):
    fake = FakeSession([requests.ConnectionError("boom")] * 10)
    monkeypatch.setattr(main, "session", fake)
    monkeypatch.setattr(main.time, "sleep", lambda s: None)

    with pytest.raises(requests.ConnectionError):
        main.get_retry("http://x")

    assert len(fake.calls) == main.MAX_RETRIES


def test_get_retry_404_nao_retenta(monkeypatch):
    fake = FakeSession([FakeResponse(status_code=404)])
    monkeypatch.setattr(main, "session", fake)
    monkeypatch.setattr(main.time, "sleep", lambda s: None)

    with pytest.raises(requests.HTTPError):
        main.get_retry("http://x")

    assert len(fake.calls) == 1


def test_varrer_categoria_para_no_404(monkeypatch):
    fake = FakeSession([FakeResponse(status_code=404)])
    monkeypatch.setattr(main, "session", fake)
    monkeypatch.setattr(main.time, "sleep", lambda s: None)

    links = main.varrer_categoria("slug-inexistente", 5, "Teste")

    assert links == []
    assert len(fake.calls) == 1


def _preparar_pasta(tmp_path, pasta=main.PASTA_OUTROS):
    d = tmp_path / pasta
    d.mkdir(parents=True, exist_ok=True)
    return d


def test_baixar_pdf_ok_com_escrita_atomica(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "PASTA_RAIZ", str(tmp_path))
    _preparar_pasta(tmp_path)
    conteudo = b"%PDF-1.4 " + b"x" * 5000
    fake = FakeSession([FakeResponse(content=conteudo)])
    monkeypatch.setattr(main, "session", fake)

    status = main.baixar_pdf("http://x/prova.pdf", "Prova Xyz Concurso")

    destino = tmp_path / main.PASTA_OUTROS / "Prova Xyz Concurso.pdf"
    assert status == "ok"
    assert destino.read_bytes() == conteudo
    assert not destino.with_name(destino.name + ".part").exists()


def test_baixar_pdf_html_retorna_nao_pdf(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "PASTA_RAIZ", str(tmp_path))
    pasta = _preparar_pasta(tmp_path)
    fake = FakeSession([FakeResponse(content=b"<html></html>", content_type="text/html")])
    monkeypatch.setattr(main, "session", fake)

    status = main.baixar_pdf("http://x", "Prova Xyz")

    assert status == "nao_pdf"
    assert list(pasta.iterdir()) == []


def test_baixar_pdf_erro_nao_deixa_residuo(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "PASTA_RAIZ", str(tmp_path))
    pasta = _preparar_pasta(tmp_path)
    fake = FakeSession([requests.ConnectionError("boom")] * 10)
    monkeypatch.setattr(main, "session", fake)
    monkeypatch.setattr(main.time, "sleep", lambda s: None)

    status = main.baixar_pdf("http://x", "Prova Xyz Erro")

    assert status == "erro"
    assert list(pasta.iterdir()) == []


def test_baixar_pdf_interrupcao_nao_polui_arquivo_final(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "PASTA_RAIZ", str(tmp_path))
    _preparar_pasta(tmp_path)

    class RespostaInterrompida(FakeResponse):
        def iter_content(self, chunk_size=None):
            yield self._content
            raise KeyboardInterrupt

    fake = FakeSession([RespostaInterrompida(content=b"%PDF-1.4 " + b"x" * 5000)])
    monkeypatch.setattr(main, "session", fake)

    with pytest.raises(KeyboardInterrupt):
        main.baixar_pdf("http://x", "Prova Xyz Kill")

    final = tmp_path / main.PASTA_OUTROS / "Prova Xyz Kill.pdf"
    assert not final.exists()


def test_import_sem_efeitos_colaterais(tmp_path):
    env = {**os.environ, "PYTHONPATH": REPO_RAIZ}
    subprocess.run(
        [sys.executable, "-c", "import main, organizar_provas"],
        cwd=tmp_path, env=env, check=True,
    )
    assert not (tmp_path / "PROVAS_TI_BRASIL").exists()
    assert not (tmp_path / "PROVAS_ORGANIZADAS").exists()
    assert not (tmp_path / "download_log.txt").exists()
    assert not (tmp_path / "organizar_log.txt").exists()
