"""End-to-end tests with isolated browser contexts and a temporary SQLCipher store."""

import os
import guidepacks
import secrets
import threading
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from wsgiref.simple_server import make_server, WSGIRequestHandler

from playwright.sync_api import sync_playwright, expect
import app
import identity
import support
import vault


class Quiet(WSGIRequestHandler):
    def log_message(self, *args):
        pass


def demo(env, start):
    name = env["PATH_INFO"].removeprefix("/") or "index.html"
    if name not in {
        "index.html",
        "vertailu.html",
        "results.js",
        "baseline.js",
        "vertailu.js",
        "vertailu.css",
        "desk.css",
        "demo.css",
        "desk.js",
        "demo.js",
        "catalog.js",
        "suggest.js",
        "language.js",
    }:
        start("404 Not Found", [])
        return [b""]
    mime = "text/" + name.split(".")[-1].replace("js", "javascript")
    start("200 OK", [("Content-Type", mime + "; charset=utf-8")])
    return [(Path(__file__).parent / "docs" / name).read_bytes()]


class BrowserChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        engine = sync_playwright().start()
        cls.addClassCleanup(engine.stop)
        cls.browser = engine.chromium.launch(channel="chrome")
        cls.addClassCleanup(cls.browser.close)

    def visit(self, local=False, width=1200):
        server = make_server("127.0.0.1", 0, demo, handler_class=Quiet)
        self.addCleanup(server.server_close)
        host = f"127.0.0.1:{server.server_port}"
        if local:
            self.enterContext(patch.object(app, "HOST", host))
            server.set_app(app.Application())
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        p = self.browser.new_page(viewport=dict(width=width, height=820))
        self.addCleanup(p.close)
        p.set_default_timeout(5000)
        errors = []
        self.addCleanup(self.assertEqual, errors, [])
        p.on("pageerror", lambda e: errors.append(str(e)))
        origin = "http://" + host

        def guard(route):
            request = route.request
            if not request.url.startswith(origin + "/") or (
                not local
                and request.resource_type not in {"document", "stylesheet", "script"}
            ):
                errors.append(request.resource_type)
                route.abort()
            else:
                route.continue_()

        p.route("**/*", guard)
        p.goto(origin)
        self.click = lambda name: p.get_by_role("button", name=name, exact=True).click()
        return p

    def test_accessibility(self):
        for local in (False, True):
            p = self.visit(local=local, width=320)
            self.scan(p, "login" if local else "demo")
            if not local:
                p.keyboard.press("Tab")
                expect(p.locator(".skip")).to_be_focused()
                p.keyboard.press("Enter")
                expect(p.locator("#demoMain")).to_be_focused()
                self.click("Tulostin ei toimi")
                self.scan(p, "chat")
                self.click("IT-tuki")
                p.locator(".preview summary").wait_for()
                self.scan(p, "staff")
        p = self.login_local("requester", english=True)
        self.scan(p, "requester")

    def scan(self, p, label):
        p.evaluate(
            Path(__file__)
            .with_name("checks")
            .joinpath("node_modules/axe-core/axe.min.js")
            .read_text()
        )
        for width in (320, 1280):
            p.set_viewport_size(dict(width=width, height=820))
            with self.subTest(view=label, width=width):
                data = p.evaluate("""async()=>{
                    const r=await axe.run(document,{runOnly:{type:"tag",values:["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa"]}});
                    return {width:document.documentElement.scrollWidth,passed:r.passes.length,
                            issues:r.violations.map(v=>[v.id,v.nodes.slice(0,4).map(n=>n.target)])}
                }""")
                self.assertGreater(data["passed"], 5)
                self.assertLessEqual(data["width"], width)
                self.assertEqual(data["issues"], [])

    def test_direct_draft_suggests_without_sending(self):
        p = self.visit()
        self.click("Tee tukipyyntö")
        p.locator("#issue").fill("Muut ei kuule mua")
        expect(p.locator("#suggestion")).to_contain_text("KB-003")
        p.locator("#issue").fill("Kahvi")
        expect(p.locator("#suggestion")).to_be_hidden()
        self.click("IT-tuki")
        expect(p.get_by_role("button", name="Avoimet 6")).to_be_visible()

    def test_demo_feedback_and_related_cases(self):
        p = self.visit()
        self.click("VPN ei yhdistä")
        self.click("KB-005 · Kyllä")
        expect(p.locator("#answer")).to_contain_text("Kiitos palautteesta")
        self.click("Ei auttanut")
        p.locator("#impact").fill("Etätyö")
        p.locator("#tried").fill("Testi")
        self.click("Vahvista ja luo esimerkkipyyntö")
        self.click("IT-tuki")
        expect(p.locator("#summary")).to_contain_text("KB-005 hyödyllinen 1")
        expect(p.get_by_text("Mahdollisesti sama ongelma", exact=False)).to_be_visible()
        self.click("#1048 · Etäyhteys ei muodostu")
        expect(p.get_by_role("heading", name="Etäyhteys ei muodostu")).to_be_visible()

    def test_guided_draft(self):
        for local in (False, True):
            p = self.login_local("requester") if local else self.visit(width=360)
            self.click("Mikrofoni ei toimi" if local else "Muut ei kuule mua")
            self.click("Rajaa ongelmaa")
            self.click("Kyllä")
            self.click("Testi ei auttanut")
            expect(p.locator("#attempted" if local else "#tried")).to_have_value(
                "KB-003 · Toimiiko mikrofoni muissa sovelluksissa? Kyllä · Testipuhelu ei auttanut."
            )
            expect(p.get_by_role("button", name="Rajaa ongelmaa")).to_have_count(0)
            expect(p.locator("#impact")).to_have_value("")

    def test_guided_limit(self):
        p = self.visit()
        p.locator("#message").fill("Ääni puuttuu")
        self.click("Lähetä")
        self.click("Mikrofoni")
        self.click("Rajaa ongelmaa")
        self.click("En voi testata")
        expect(p.locator("#tried")).to_have_value("KB-003 · Testipuhelu jäi tekemättä.")
        self.assertNotIn("muissa sovelluksissa", p.locator("#answer").inner_text())

    def test_comparison(self):
        p = self.visit(width=320)
        p.get_by_role("link", name="Hakuvertailu").click()
        expect(p.locator("#cards article").first).to_contain_text("34 / 40")
        p.select_option("#run", "after")
        expect(p.locator("#cards article").first).to_contain_text("37 / 40")
        p.select_option("#type", "-")
        expect(p.locator("#cases details")).to_have_count(8)
        p.check("#miss")
        expect(p.locator("#cases")).to_contain_text("Ei poikkeamia")
        p.uncheck("#miss")
        p.locator("summary").first.click()
        self.scan(p, "comparison")

    def test_mobile_self_service(self):
        p = self.visit(width=375)
        self.click("Muut ei kuule mua")
        expect(p.get_by_role("log")).to_contain_text("KB-003")
        p.locator(".lookupPath summary").first.click()
        expect(p.locator(".lookupPath li").last).to_have_text("Ohje löytyi sanahaulla")
        self.assertTrue(
            p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        )
        self.click("Ohje auttoi")
        expect(p.get_by_role("log")).not_to_contain_text("Muut ei kuule mua")
        self.click("IT-tuki")
        expect(p.get_by_role("button", name="Avoimet 6")).to_be_visible()

    def test_user_to_staff_and_back(self):
        p = self.visit()
        self.click("Tulostin ei toimi")
        expect(p.get_by_role("log")).to_contain_text("KB-001")
        self.click("Ei auttanut")
        expect(p.locator("#issue")).to_have_value("Tulostin ei toimi")
        p.locator("#issue").fill("Tulostus pysähtyi")
        p.locator("#impact").fill("Lähetys odottaa")
        p.locator("#tried").fill("Testisivu")
        self.click("Vahvista ja luo esimerkkipyyntö")
        expect(p.locator("#own")).to_contain_text("#1049")
        self.click("IT-tuki")
        expect(p.get_by_role("heading", name="Tulostus pysähtyi")).to_be_visible()
        p.get_by_role("combobox", name="Tila", exact=True).select_option("Ratkaistu")
        p.get_by_label("Sisäinen muistiinpano").fill("Sisäinen testimerkintä")
        p.get_by_label("Ratkaisu käyttäjälle").fill("Jono vapautettiin")
        self.click("Tallenna muutokset")
        self.click("Käyttäjä")
        expect(p.locator("#own")).to_contain_text("Jono vapautettiin")
        expect(p.locator("#own")).not_to_contain_text("Sisäinen testimerkintä")
        p.reload()
        expect(p.locator("#own")).not_to_contain_text("#1049")

    def test_miss_and_privacy(self):
        p = self.visit()
        for message in ["token: demo", "<b>tuntematon</b>", "kahvinkeitin"]:
            p.locator("#message").fill(message)
            self.click("Lähetä")
        expect(p.locator("#answer b")).to_have_count(0)
        expect(p.locator("#answer")).not_to_contain_text("token:")
        expect(p.locator("#issue")).to_have_value("<b>tuntematon</b>")
        self.click("IT-tuki")
        expect(p.get_by_role("button", name="Avoimet 6")).to_be_visible()

    def test_english_demo(self):
        p = self.visit(width=375)
        p.once("dialog", lambda d: d.accept())
        p.get_by_role("link", name="English").click()
        self.click("Printer is not working")
        expect(p.locator("#answer")).to_contain_text("Check the selected printer")
        self.click("That did not help")
        p.locator("#impact").fill("Work delayed")
        p.locator("#tried").fill("Test page")
        self.click("Confirm and create demo ticket")
        expect(p.locator("#own")).to_contain_text("#1049 · New")
        self.click("IT support")
        p.locator(".preview summary").click()
        for target in ["Jira", "ServiceNow"]:
            self.click(target)
            expect(p.locator(".preview pre")).to_contain_text('"sent": false')
        expect(p.get_by_role("button", name="Open 7")).to_be_visible()
        expect(p.get_by_role("combobox", name="Status", exact=True)).to_have_value(
            "Uusi"
        )
        self.click("Take ticket #1048")
        expect(p.get_by_role("button", name="Fill sample resolution")).to_be_visible()
        self.assertTrue(
            p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        )

    def test_english_local(self):
        p = self.login_local("requester", english=True)
        self.click("Printer is not printing")
        expect(p.locator("#log")).to_contain_text("Check the selected printer")
        p.locator("#impact").fill("Waiting")
        p.locator("#attempted").fill("Checked queue")
        p.once("dialog", lambda d: d.accept())
        self.click("Submit ticket")
        expect(p.locator("#result")).to_contain_text("Saved as ticket")
        self.click("My tickets")
        expect(p.locator("#items")).to_contain_text("Printer is not printing")

    def login_local(self, role, english=False):
        folder = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(vault, "KEY", folder / "key"))
        self.enterContext(patch.object(vault, "DATABASE", folder / "test.db"))
        self.enterContext(patch.object(app, "ollama", side_effect=AssertionError))
        vault.create_key()
        password = secrets.token_urlsafe(24)
        with closing(vault.connect(create=True)) as db:
            support.initialize(db)
            identity.create(db, "demo", role, password, reset=False)
        p = self.visit(local=True)
        if english:
            p.get_by_role("link", name="English").click()
            p.get_by_label("Username").fill("demo")
            p.get_by_label("Password", exact=True).fill(password)
            self.click("Sign in")
            return p
        p.get_by_label("Käyttäjätunnus").fill("demo")
        p.get_by_label("Salasana", exact=True).fill(password)
        self.click("Kirjaudu")
        return p

    def test_admin_vocabulary_and_statistics(self):
        p = self.login_local("admin")
        self.click("Ohjepankki")
        p.get_by_label("Uusi hakusana").fill("printterii")
        p.once("dialog", lambda d: d.accept())
        self.click("Hyväksy hakusana")
        expect(p.get_by_text("Poista printterii · KB-001")).to_be_visible()
        self.click("Sulje")
        p.locator("#msg").fill("printterii")
        self.click("Lähetä")
        expect(p.locator("#log")).to_contain_text("hakusanoilla ilman kielimallia")
        p.locator(".lookupPath summary").first.click()
        expect(p.locator(".lookupPath li").first).to_have_text(
            "Tunnisteiden peittosäännöt suoritettu"
        )
        self.click("Haun toiminta")
        expect(p.locator("#content")).to_contain_text("qwen2.5:3b")
        self.click("Sulje")
        self.click("KB-001 · Ei")
        expect(p.locator("#log")).to_contain_text("Kiitos palautteesta")
        self.click("Tilastot")
        expect(p.locator("#content")).to_contain_text("Mahdolliset häiriöt")
        expect(p.locator("#content")).to_contain_text("Ei auttanut 1")
        expect(p.locator("#content")).to_contain_text("Ohje löytyi 1")

    def test_demo_incident(self):
        p = self.visit(width=375)
        self.click("IT-tuki")
        p.get_by_text("Häiriötiedotteen hallinta").click()
        p.once("dialog", lambda d: d.accept())
        self.click("Julkaise tiedote")
        expect(p.locator(".outage")).to_contain_text("VPN")
        self.click("Käyttäjä")
        expect(p.locator(".outage")).to_contain_text("Tutkitaan")
        expect(p.get_by_text("Häiriötiedotteen hallinta")).to_be_hidden()
        self.assertTrue(
            p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        )
        p.reload()
        expect(p.locator(".outage")).to_have_count(0)

    def test_local_incident(self):
        p = self.login_local("support")
        p.get_by_text("Häiriötiedotteen hallinta").click()
        p.once("dialog", lambda d: d.accept())
        self.click("Julkaise tiedote")
        expect(p.locator(".outage")).to_contain_text("VPN")
        p.once("dialog", lambda d: d.accept())
        self.click("Päätä häiriö")
        expect(p.locator(".outage")).to_have_count(0)

    def test_demo_clarify_once(self):
        p = self.visit()
        p.locator("#message").fill("Ääni ei toimi")
        self.click("Lähetä")
        self.click("Kuulokkeet")
        expect(p.locator("#answer")).to_contain_text("KB-008")
        self.click("Ei auttanut")
        expect(p.locator("#issue")).to_have_value("Ääni ei toimi · Kuulokkeet")

    def test_local_clarify_once(self):
        p = self.login_local("requester")
        p.locator("#msg").fill("Kuva puuttuu")
        self.click("Lähetä")
        self.click("Kamera")
        expect(p.locator("#log")).to_contain_text("KB-007")
        expect(p.locator("#issue")).to_have_value("Kuva puuttuu · Kamera")

    def test_encrypted_guide_roundtrip(self):
        self.enterContext(
            patch.dict(
                os.environ,
                {"SUPPORT_EXPORT_GUIDES": "1", "SUPPORT_TRUSTED_SIGNERS": ""},
            )
        )
        p = self.login_local("admin")
        os.environ["SUPPORT_TRUSTED_SIGNERS"] = guidepacks.create_signer()
        with closing(vault.connect()) as db:
            guidepacks.commit(
                db, guidepacks.read_local(Path("esimerkkiohjeet.md")), "test"
            )
        self.click("Ohjepankki")
        self.click("Ohjeiden siirto")
        p.get_by_role("checkbox", name="Kokoustilan kuvan jako").check()
        secret = secrets.token_urlsafe(24)
        p.get_by_label("Uusi pakettisalasana").fill(secret)
        p.get_by_label("Vahvista pakettisalasana").fill(secret)
        p.once("dialog", lambda d: d.accept())
        with p.expect_download() as download:
            self.click("Lataa salattu paketti")
        raw = download.value.path().read_bytes()
        self.assertTrue(raw.startswith(b"ITKB1"))
        self.assertNotIn(b"kuvanjako", raw)
        with closing(vault.connect()) as db, db:
            db.execute("DELETE FROM cards")
        p.get_by_label("Ohjepaketti", exact=True).set_input_files(download.value.path())
        p.get_by_label("Paketin salasana").fill("wrong")
        self.click("Tarkista allekirjoitus ja sisältö")
        expect(p.locator("#panelStatus")).to_contain_text("ei hyväksytty")
        p.get_by_label("Paketin salasana").fill(secret)
        self.click("Tarkista allekirjoitus ja sisältö")
        expect(p.locator("#panelTitle")).to_have_text("Hyväksy ohjeet")
        p.get_by_role("checkbox", name="Kokoustilan kuvan jako").check()
        p.once("dialog", lambda d: d.accept())
        self.click("Hyväksy valitut ohjeet")
        expect(p.locator("#panelTitle")).to_have_text("Ohjeet tuotu")
        with closing(vault.connect()) as db:
            self.assertTrue(support.search(db, "kuvanjako"))
            self.assertFalse(support.search(db, "kulkukortti"))

    def test_report_files(self):
        self.enterContext(
            patch.dict(
                os.environ, {"SUPPORT_NAME": "Kidepolku", "SUPPORT_THEME": "teal"}
            )
        )
        p = self.login_local("requester")
        expect(p.locator("#brand")).to_have_text("Kidepolku")
        with closing(vault.connect()) as db:
            app.process(
                db,
                "/save",
                dict(confirmed=True, issue="=1+2", impact="Demo", attempted="None"),
                "demo",
            )
        self.click("Omat pyynnöt")
        self.click("Raportti")
        with p.expect_download() as download:
            self.click("Lataa CSV")
        self.assertIn("'=1+2", download.value.path().read_text())
        p.evaluate("window.print=()=>{}")
        self.click("Tulosta tai tallenna PDF")
        p.emulate_media(media="print")
        expect(p.locator("#printReport")).to_contain_text("=1+2")
        expect(p.locator("#panel")).to_be_hidden()
        self.assertTrue(p.pdf().startswith(b"%PDF-"))

    def test_local_requester(self):
        p = self.login_local("requester")
        p.get_by_label("Viesti", exact=True).fill("Muut ei kuule mua")
        self.click("Lähetä")
        expect(p.locator("#log")).to_contain_text("KB-003")
        self.click("KB-003 · Kyllä")
        expect(p.locator("#log")).to_contain_text("Kiitos palautteesta")
        p.once("dialog", lambda d: d.accept())
        self.click("Ongelma ratkesi")
        expect(p.locator("#issue")).to_have_value("")
        self.click("Tulostin ei tulosta")
        self.click("Tarvitsen tukea")
        p.locator("#impact").fill("Lähetys odottaa")
        p.locator("#attempted").fill("Testisivu")
        self.click("Tarkista luonnos")
        self.click("Käytä ehdotusta")
        with p.expect_event("dialog"):
            p.once("dialog", lambda d: d.dismiss())
            self.click("Tallenna tukipyyntö")
        with closing(vault.connect()) as db:
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM tickets").fetchone()[0], 0
            )
        p.once("dialog", lambda d: d.accept())
        self.click("Tallenna tukipyyntö")
        expect(p.locator("#result")).to_contain_text("#1")
        self.click("Omat pyynnöt")
        expect(p.locator("#items")).to_contain_text("Tulostin ei tulosta")


if __name__ == "__main__":
    unittest.main(verbosity=2)
