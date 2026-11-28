from fastapi.testclient import TestClient

from app import memory
from app.main import app
from tests.test_memory import location


def test_database_is_committed_before_http_success_starts(client, factory, user_id):
    observations = []

    class Probe:
        async def __call__(self, scope, receive, send):
            async def inspect_send(message):
                if message["type"] == "http.response.start" and message["status"] == 200:
                    with factory() as independent:
                        observations.append(memory.revision(independent, user_id))
                await send(message)

            await app(scope, receive, inspect_send)

    probe = TestClient(Probe())
    response = probe.post(
        "/api/v1/preferences", json={"changes": [location().model_dump(mode="json")], "expected_revision": 0}
    )
    probe.close()
    assert response.status_code == 200 and observations == [1]
