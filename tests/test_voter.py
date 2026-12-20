"""Unit tests for voter.py."""

import pytest

from voter import count_votes


@pytest.mark.parametrize(
    "votes, expected",
    [
        (["cube", "cube", "sphere"], "cube"),
        (["pyramid", "pyramid", "pyramid"], "pyramid"),
        (["sphere", "cube", "sphere"], "sphere"),
        (["sphere", "pyramid", "cube"], "recycle"),
        (["cube", "sphere", "cube", "sphere"], "recycle"),
        ([], "recycle"),
        (["cube"], "cube"),
        (["unknown", "unknown", "cube"], "unknown"),
        (["nothing", "nothing", "sphere"], "nothing"),
        (["cube", "cube", "cube", "sphere", "pyramid"], "cube"),
    ],
)
def test_count_votes(votes, expected):
    assert count_votes(votes) == expected
