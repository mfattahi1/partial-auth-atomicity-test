"""Mock authentication adapter for safe local demonstration."""


def perform_partial_auth_step(client, log):
    # Simulates completion of step 1 only. No credential or OEM-specific data is used.
    return "mock-step1-complete"
