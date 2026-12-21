import unittest
from pathlib import Path
from unittest.mock import patch

from teo import create_app
from teo.knowledge import wallet


class CurrencyIconTests(unittest.TestCase):
    def test_all_currency_labels(self):
        app = create_app()
        css = (Path(app.static_folder) / "css" / "wallet.css").read_text(encoding="utf-8")
        for path in ("/wallet", "/exchange"):
            response = app.test_client().get(path)
            self.assertIn("img-src 'self' https://render.guildwars2.com;", response.headers["Content-Security-Policy"])
            for name in wallet.CURRENCIES.values():
                self.assertIn(f'data-currency="{name}">{name}</span>', response.get_data(as_text=True))
                self.assertIn(f'[data-currency="{name}"]' + '{--currency-art:url("https://render.guildwars2.com/file/', css)

    @patch.object(wallet, "prices", return_value=(dict.fromkeys(wallet.ITEMS, 2500), "now"))
    def test_unbound_magic_recommendation(self, _):
        data = dict.fromkeys(wallet.FIELDS.values(), 0)
        data.update(unbound=1250, coin=10000, gifts=0, agents=0, reserve=0,
                    access=["S3", "HeartOfThorns"], focus="Unbound Magic")
        response = create_app().test_client().post("/wallet/plan", json=data,
            headers={"Origin": "http://localhost", "X-TEO": "wallet"})
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.data.count(b'data-currency="Unbound Magic"'), 2)
