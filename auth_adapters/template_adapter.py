"""Template for an authorized lab authentication adapter.

Do not commit proprietary certificates, OEM-specific identifiers, secrets,
or internal protocol details to a public repository.
"""


def perform_partial_auth_step(client, log):
    raise NotImplementedError(
        "Implement only the first step of your authorized lab authentication flow here."
    )
