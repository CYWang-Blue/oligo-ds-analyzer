# Synthetic data only

Run locally on loopback. Streamlit receives inputs in server memory. This entry point uses no application logging, persistent profile storage, cross-session cache, external analytics or outbound profile requests. Downloads are generated in memory and include inputs and settings. Browser history, saved files, host diagnostics, framework session retention and infrastructure logs are outside the reset control. Reset replaces widget state and cannot securely erase memory or previous downloads.

Use only non-confidential synthetic values and neutral IDs. Keep telemetry disabled as shown in DESIGN.md. Never expose an unauthenticated server to sensitive data. Review hosting, dependency updates, resource limits and access controls separately before any release. Numeric and ID checks constrain calculations but do not establish biological validity or protect a public host against abusive traffic.
