from app.assistants.registry import ASSISTANTS, public_assistants

def test_assistant_registry_has_expected_specialists():
    assert {"general", "career", "education", "moving", "business", "legal", "safety"} <= set(ASSISTANTS)
    assert len(public_assistants()) == len(ASSISTANTS)
