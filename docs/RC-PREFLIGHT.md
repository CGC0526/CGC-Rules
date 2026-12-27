# 5.0 RC preflight (PR #50, historical evidence)

The RC/preflight described below was an isolated pre-release drill. v5.0.0 has since been formally released; see [formal acceptance](AUDIT.md) and [current handoff](../HANDOFF.md). The forward recovery contract remains applicable but is not an independently deployable release. Do not use the archived Beta branch as a subscription endpoint.
 
## Approved exact Translate intent

The existing `translate` independent subscription contains exactly two DOMAIN
matches: `translate.googleapis.com` and `translate.google.com`. No new provider,
parent suffix, or rule payload change is needed. For CGC's configuration, place
that standalone provider with DIRECT before the broader Google/family/suite,
Global and regional providers; keep the four approved E18 exact host overrides
and all other ordering intact. Equivalently, in a separate test copy only:

```
DOMAIN,translate.googleapis.com,DIRECT
DOMAIN,translate.google.com,DIRECT
```

Do not install both mechanisms unnecessarily. This records CGC's configuration
intent, not a universally hardwired provider policy. No private configuration
or MITM setting is changed. The RC tests enforce exact-host routing metadata,
client format payload preservation, forward/reverse precedence and boundaries.
Linux Mihomo tests use two isolated mock policies, not live network traffic.
Loon single-provider device verification is separately recorded, not inferred.

## Compatibility recovery drill

A direct move back to the 4.2 product would lose new 5.0 stable addresses and
is not an acceptable rollback. Keep prior Stable and every historical Fixed
unchanged. Before approval, independently verify both entire manifests and
exercise physical restoration without publishing anything:

```sh
python -m build.recovery_plan --prior /verified/stable-tree --candidate dist --out /tmp/recovery-plan.json
```

The drill restores exact prior rule bytes at still-live old paths while
keeping newly added paths and their IDs. New aliases resolve to canonical
restored bytes. Historical retired paths stay retired. Corruption and missing
paths are explicitly injected and rejected. The result is a **non-deployable**
rule-payload contract, not a valid release or a Stable ref action.

If an actual incident warrants recovery after 5.0, prepare a separately
reviewed higher-version source (e.g. 5.0.1), reconstruct its build from that
source, and verify it against the full contract:

```sh
python -m build.recovery_plan --verify-forward dist --plan /tmp/recovery-plan.json
```

This checks all candidate file paths, IDs, retirement history and target rule
bytes; source reconstruction, source integrity, semantic and compatibility
tests and normal promotion gates must still pass. Do not deploy a mixed
manifest, bypass an approval, or repoint Stable at an incompatible old tree.
The drill is neither a built 5.0.1 nor a tested production rollback.

## Release boundary

RC preflight only reads fixed baselines, generates artifacts and runs tests
on the draft. The pinned strict source rehearsal is not a main freeze receipt.
CGC approval, the normal verified main candidate receipt and approved
promotion are still mandatory. Original E17/E18 fixed candidates remain
immutable. No main/Stable update or release occurs in this workflow.
