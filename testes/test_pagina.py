"""A página do GitHub Pages precisa funcionar dentro de uma subpasta. Não carrega os modelos."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import app
from ferramentas.gerar_pagina import adaptar


class Pagina(unittest.TestCase):
    def test_os_arquivos_tem_endereco_relativo(self):
        pagina = adaptar(app.test_client().get("/").get_data(as_text=True))
        self.assertNotIn("/static/", pagina)
        self.assertIn("url('static/imagens/seiya-de-pegaso.webp')", pagina)
        self.assertIn('<body data-respostas="respostas.json"', pagina)


if __name__ == "__main__":
    unittest.main()
