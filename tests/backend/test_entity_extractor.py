"""
tests/backend/test_entity_extractor.py — Unit tests for JSON parsing
"""
import os
import sys
import json

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../backend"))

from knowledge_graph.entity_extractor import _parse_json


def test_valid_json():
    text = json.dumps({"entities": [{"name": "AWS", "type": "ORG", "description": "Cloud"}], "relationships": []})
    result = _parse_json(text)
    assert len(result["entities"]) == 1
    assert result["entities"][0]["name"] == "AWS"


def test_json_in_markdown_code_fence():
    text = '```json\n{"entities": [], "relationships": []}\n```'
    result = _parse_json(text)
    assert "entities" in result
    assert "relationships" in result


def test_json_with_text_preamble():
    payload = {"entities": [{"name": "GDPR", "type": "REGULATION", "description": "EU law"}], "relationships": []}
    text = f"Here are the extracted entities:\n{json.dumps(payload)}"
    result = _parse_json(text)
    assert len(result["entities"]) == 1
    assert result["entities"][0]["name"] == "GDPR"


def test_fallback_on_non_json():
    result = _parse_json("I cannot extract anything from this text.")
    assert result["entities"] == []
    assert result["relationships"] == []


def test_plain_code_fence():
    payload = {"entities": [{"name": "Neo4j", "type": "TECH"}], "relationships": []}
    text = f"```\n{json.dumps(payload)}\n```"
    result = _parse_json(text)
    assert len(result["entities"]) == 1


def test_relationship_extraction():
    payload = {
        "entities": [
            {"name": "Lambda", "type": "SERVICE", "description": "FaaS"},
            {"name": "API Gateway", "type": "SERVICE", "description": "API proxy"},
        ],
        "relationships": [{"from": "API Gateway", "to": "Lambda", "type": "TRIGGERS"}],
    }
    result = _parse_json(json.dumps(payload))
    assert len(result["relationships"]) == 1
    assert result["relationships"][0]["type"] == "TRIGGERS"
