# MIRIX used in the evaluation

We contribute to MIRIX, and this is MIRIX 2.0 (`naacl-2027-demo`) with patches of our own.
We chose them after seeing the questions of a development recording, `gate-01`, which is
not one of the five scored recordings. The scores are not scores of the unpatched release.
The [integration](../../../mirix/README.md) uses a different revision of MIRIX and its own
patch set. Do not stack the two sets.

## Build it

From `benchmark/` on Linux with Docker and Git:

```sh
bash systems/mirix/install.sh
```

Then use the adapter `mirix` in [the question runner](../../QUESTIONS.md) and start the
[common embedding service](../IMAGES.md). The adapter supplies the database, clock, image,
model settings and proxy credentials.

To inspect the same source without building images, start in `benchmark/` with an unused
destination:

```sh
set -eu
src=$PWD/.cache/mirix-method; patches=$PWD/systems/mirix/patches
git clone https://github.com/Mirix-AI/MIRIX.git "$src"
git -C "$src" checkout --detach 9077e4b229dd8f61c5703b431a97788c6b61acfb
while IFS= read -r file; do git -C "$src" apply "$patches/$file"; done < "$patches/series"
```

## The patches

Repairs, always on:

| Patch | What was wrong |
|---|---|
| [1](patches/1-full-text-search.patch) Full-text search | The query left out the source and prior-value fields, so every event and fact it found failed validation. |
| [2](patches/2-embedding-model.patch) Embedding model | The OpenAI embedding client ignored the configured model. Our adapter uses the OpenRouter path, which already passed it on. |
| [3](patches/3-pictures-in-use.patch) Pictures in use | An image could be deleted while another agent still used it, and later writes failed. |

Changes, each with a switch that is on by default in [compose.yml](compose.yml). Set one to
`false` in the environment before a fresh run to leave it out. That is a different experiment.

| Patch and switch | What changes and why |
|---|---|
| [4](patches/4-vault-values.patch) `SYS_VAULT_VALUES` | Return a vault value with its caption. A caption alone cannot answer a question about the value. Mask likely secrets and high-sensitivity entries. This heuristic is not a privacy guarantee. |
| [5](patches/5-one-rank.patch) `SYS_ONE_RANK` | Search with the text as it was asked, without the model call that first extracts topics from it. Split long records into passages of about 400 characters. Combine BM25 and embedding cosine ranks by summing `1/(60 + rank)`. Check up to 400 candidates for repeats at 90% word coverage. Return up to 150 in one order, so that the kinds of memory compete for the same space. Core text stands apart. |
| [6](patches/6-only-new-lines.patch) `SYS_ONLY_NEW_LINES` | For transcribed screens, keep the time and window but omit repeated lines. Compare figures and 90% word coverage against the last 1,000 pieces. It has no effect on screenshots. |
| [7](patches/7-events-only-added.patch) `SYS_EVENTS_ONLY_ADDED` | Append events instead of merging them. Ask for what was open and what changed. A merge can erase intermediate steps, such as sending a draft. |
| [8](patches/8-former-values.patch) `SYS_FORMER_VALUES` | Replace a fact only if the names have word-set overlap of at least 0.5 (intersection over union). Keep displaced text with its end time. An earlier value can still be the answer. |

[optional-kept-vectors.patch](patches/optional-kept-vectors.patch) is not in `series`, and
the scores come from the build without it. It keeps the passage vectors in PostgreSQL and
loads them at start, so that the first search after a restart takes about 2 seconds. It adds
no ranking rule. The returned text was the same for 48 of 48 job requests in two scenes,
before and after five restarts each. To try it, run
`git -C "$src" apply "$patches/optional-kept-vectors.patch"` after the loop. Include the
cache in your retention and deletion rules.
