"""Unit tests for rules engine matching and priority ordering."""
from ghostsort.domain.enums import ConflictPolicy
from ghostsort.domain.models import FileRecord, OrganizationRule
from ghostsort.intelligence.rules_engine import RulesEngine


def test_rule_matching_by_keyword_and_extension():
    rules = [
        OrganizationRule(
            id="rule_finance",
            name="Finance Rule",
            enabled=True,
            priority=10,
            conditions={"extensions": [".pdf"], "keywords": ["invoice", "tax"]},
            destination_template="Documents/Finance",
            conflict_policy=ConflictPolicy.SUGGEST_NAME
        ),
        OrganizationRule(
            id="rule_general_doc",
            name="General Doc Rule",
            enabled=True,
            priority=50,
            conditions={"extensions": [".pdf"]},
            destination_template="Documents/Other",
            conflict_policy=ConflictPolicy.SUGGEST_NAME
        ),
    ]

    engine = RulesEngine(rules)

    # File with invoice keyword in name
    f1 = FileRecord(
        id="1", path="C:/invoice_march.pdf", name="invoice_march.pdf",
        extension=".pdf", size_bytes=500, created_at=0, modified_at=0
    )
    match = engine.evaluate(f1)
    assert match is not None
    rule, evidence = match
    assert rule.id == "rule_finance"
    assert rule.destination_template == "Documents/Finance"

    # File without keywords should fall back to lower priority rule
    f2 = FileRecord(
        id="2", path="C:/random_reading.pdf", name="random_reading.pdf",
        extension=".pdf", size_bytes=500, created_at=0, modified_at=0
    )
    match2 = engine.evaluate(f2)
    assert match2 is not None
    rule2, evidence2 = match2
    assert rule2.id == "rule_general_doc"
