"""Reference validation verifies provenance without importing author programs."""

import hashlib
from types import SimpleNamespace

import pytest

from scripts.validate_p2_reference import _load_author_function


def test_reference_extraction_does_not_execute_surrounding_program(tmp_path):
    source = tmp_path / "author.py"
    source.write_text(
        "raise AssertionError('the surrounding author program must not run')\n"
        "def get_sampling_discrepancy_analytic(ref, score, labels):\n"
        "    return torch.offset + labels\n"
    )
    function, tree = _load_author_function(
        source, hashlib.sha256(source.read_bytes()).hexdigest(), SimpleNamespace(offset=7)
    )
    assert function(None, None, 5) == 12
    assert "get_sampling_discrepancy_analytic" in tree


def test_modified_reference_is_rejected_before_parsing_or_execution(tmp_path):
    source = tmp_path / "author.py"
    source.write_text("this is deliberately invalid Python !")
    with pytest.raises(ValueError, match="SHA256"):
        _load_author_function(source, "0" * 64, None)
