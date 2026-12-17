# IT Support Assistant 1.6.0

[Browser demo](https://jkustaa.github.io/it-support-assistant/?lang=en) · [Finnish demo](https://jkustaa.github.io/it-support-assistant/) · [OpenAPI](openapi.json)

Search approved troubleshooting guides, turn an unresolved question into an editable ticket and track it through the support queue. The browser demo uses fictional data and resets on reload. It runs without authentication, persistence or a language model.

## Optional local incident intake · 1.6.0

[Enterprise Infrastructure Lab](https://github.com/jkustaa/enterprise-infrastructure-lab/blob/main/WEBHOOK.md) can send one narrowly defined Alertmanager event to a separate loopback listener. Two real local drills produced one P1 ticket each, including a retry after disconnection. Recovery adds a note. Staff must verify and confirm resolution. [Setup and trust boundary in Finnish](INTEGRAATIOT.md#alertmanager).

## Search comparison · 1.5.0

[Explore the two runs](https://jkustaa.github.io/it-support-assistant/vertailu.html).
On 40 new synthetic cases, keyword and hybrid search each matched 34 expected
first responses. After inspecting the errors and revising the rules, both
matched 37 on the same set. Vector retrieval matched 20 in both runs.
These counts include clarification and abstention. They do not measure resolved tickets.

## Try the workflow

In the Finnish demo, select **Muut ei kuule mua**. Inspect the search steps for microphone guide KB-003. Choose **Rajaa ongelmaa**, **Kyllä** and **Testi ei auttanut**, describe the impact and confirm the draft. Switch to **IT-tuki**, record a resolution and mark the ticket **Ratkaistu**. Return to the requester view to check the answer.

![Self-service search](kuvat/itsepalvelu.png)
![Support queue](kuvat/tyojono.png)

## Local architecture

The Python service checks permissions and searches approved articles by keyword. A match includes a source identifier. Ambiguous requests prompt clarification. Optional hybrid retrieval and Qwen can review candidates when keyword search misses. The requester reviews the draft before submission to SQLCipher.

## Run and test

Install uv on macOS or Linux and run `./start.sh` from the repository root. The first run downloads dependencies and prompts for an administrator password. Open [the local service](http://127.0.0.1:8765/?lang=en). Stop with Ctrl+C. Run `.venv/bin/python -m unittest` for local tests.

Keyword search matched 105 of 106 expected outcomes in the Finnish evaluation. In a separate four-question comparison it scored 4/4 versus 1/4 for the model route without the initial keyword step. These small synthetic evaluations do not establish production accuracy. No external security audit has been performed.

## Technical references in Finnish

[Tests and limitations](TESTAUS.md) · [User guide](KAYTTO.md) · [Architecture](ARKKITEHTUURI.md) · [Decisions](ADR.md) · [Guide packs](OHJEPAKETIT.md) · [Security](SECURITY.md) · [Integrations](INTEGRAATIOT.md) · [Deployment](KAYTTO-14.md) · [Server operations](PALVELIN.md)
