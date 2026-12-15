# Try STIX and TAXII in Mallory

A suspicious invoice leads to a sign-in page, a mail relay and an attachment.
Follow the evidence in five small STIX 2.1 examples. All observations and
attributions are fictional, including links to real entity names.

**[Download the examples](https://github.com/malloryai/stix-examples/archive/refs/heads/main.zip)**
and unzip them. Start with the files below, or [try TAXII](#try-taxii) with Python.

## Start with a file

Use a trial organization with no automated delivery to production. As an owner
with [file import access](https://docs.mallory.ai/integrations/file-import),
open **Sources → Add Source**. Name it **Invoice trial**, select **STIX 2.1
bundle**, then **Create Source**.

For each file, select **Upload and validate**, review the preview, then select
**Import records**. Wait for **Imported** before the next file. Look up each
value in **Intelligence → Explore → Observables**.

### 1. Check a verdict

Import [01-indicators.json](examples/01-indicators.json). Search for
`login.invoice.example` and open **Opinions**. Find the malicious verdict from
**Invoice trial**. The indicator supplies confidence 85 (high), the
`invoice-trial` tag and TLP:CLEAR. Compare the suspicious relay `192.0.2.10`
and the malicious SHA-256 hash.

### 2. Follow a relationship

Import [02-relationships.json](examples/02-relationships.json) into **Invoice trial**.
It references the indicator IDs from step 1. From the sign-in domain, open
**Related observables** and follow the links.

```text
login.invoice.example → related-to → cdn.invoice.example → resolves-to → 192.0.2.44
```

The two new values have unknown verdicts. The `indicates` relationships also
link the sign-in domain to APT29 and the attachment hash to Emotet when
Mallory recognizes those entities.

### 3. Record a sighting

Import [03-sightings.json](examples/03-sightings.json) into **Invoice trial**.
The `sighting_of_ref` points to the sign-in indicator. Open **Sightings** on
`login.invoice.example` and look for December 1, 2026 at 09:15 UTC. The sighting
leaves the verdict unchanged. Both TAXII modes skip sightings.

### 4. Correct a false positive

Use **Invoice trial** for all three files. Check its opinion on
`preview.invoice.example` after each import.

| Import in order | What changes | Verdict |
| --- | --- | --- |
| [original.json](examples/04-updates/original.json) | An analyst flags the preview page. | Malicious |
| [revised.json](examples/04-updates/revised.json) | The analyst confirms a false positive. | Benign |
| [revoked.json](examples/04-updates/revoked.json) | The analyst withdraws the assessment. | Unknown |

Keep the indicator's `id`, `created` and `pattern` stable. Advance `modified`
for each revision. Omitting an indicator from a later bundle leaves it in place.

### 5. Compare providers

Create **two new STIX file sources**. Import [provider-a.json](examples/05-multiple-sources/provider-a.json)
into **Provider A** and [provider-b.json](examples/05-multiple-sources/provider-b.json)
into **Provider B**. Open **Opinions** on `redirect.invoice.example`. A calls it
malicious and B calls it benign. Check the source on each opinion before
drawing a conclusion from the overall score.

**Make it yours.** Copy the first bundle, keep one indicator, change the value
in `pattern` and set your own `labels`. Use fresh UUIDs for the new bundle and
indicator, keeping the `bundle--` and `indicator--` prefixes. Update any references
to the indicator. See [STIX file imports](https://docs.mallory.ai/integrations/file-import/stix-bundle).

## Try TAXII

Run the read-only demo from the unzipped directory with Python 3.11 or later.
It uses only the standard library.

```sh
python3 server.py
```

In a second terminal, check discovery and the collection list.

```sh
curl http://127.0.0.1:8765/taxii2/
curl http://127.0.0.1:8765/api/collections/
```

Mallory requires a public HTTPS URL. This demo has no authentication. Use
only the supplied synthetic files. Forward a temporary HTTPS tunnel to
`http://127.0.0.1:8765`. Stop the Python process with Ctrl+C and restart it
with your tunnel's origin in place of the example below.

```sh
python3 server.py --origin https://trial.example
```

In [TAXII setup](https://docs.mallory.ai/integrations/taxii), enter your public
URL ending in `/taxii2/`, choose **None** for authentication and select
**Test connection**. Choose the mode before selecting **Add source** for each
collection. Each source keeps its own history and mode.

| Collection | Mode | What to check |
| --- | --- | --- |
| Investigation | Extended STIX | Steps 1 and 2 together, including both observable links |
| Updates | Indicators only | The original verdict from step 4 |
| Provider A and Provider B | Indicators only | The two opinions from step 5 |

Check **View source → Statistics → Last successful publication**. To replay
step 4, keep the same tunnel open. Restart the server with the same `--origin`
and add `--stage revised`. Wait for the benign opinion before restarting with
`--stage revoked`. Each stage adds a newer version to the collection.

When finished, stop the demo sources and close the tunnel and server.
