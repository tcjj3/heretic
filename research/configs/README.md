# Research configs

Keep experiment-specific Heretic TOML files here.

Rules:
1. Never overwrite a config after it has produced a recorded run; create a new version instead.
2. Record explicit system prompt and response-prefix policy.
3. Keep early smoke runs small (for example 5 trials) before scaling search.
4. Prefer unquantized resident weights for research fidelity when hardware permits.
5. Dataset files must be frozen and hashed before optimization.
