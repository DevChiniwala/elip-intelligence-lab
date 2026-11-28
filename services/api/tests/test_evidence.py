from app.evaluations import evidence_supported
from app.seed import PROFILE, corpus


def test_evidence_support_rejects_invented_claim_and_wrong_job():
    job = corpus()[30]
    evidence = {
        "reference": "profile:skills:python",
        "job_reference": "job:syn-030:required_skills",
        "claim": "Shared skill: python",
    }
    assert evidence_supported(evidence, job, [], PROFILE)
    assert not evidence_supported({**evidence, "claim": "Guaranteed offer"}, job, [], PROFILE)
    assert not evidence_supported(
        {**evidence, "job_reference": "job:syn-031:required_skills"}, job, [], PROFILE
    )
    assert not evidence_supported({**evidence, "reference": "invented:python"}, job, [], PROFILE)
