import pytest

from smartlocker.codes import generate_code


def test_code_has_requested_length_and_is_numeric():
    code = generate_code(lambda c: False)
    assert len(code) == 6 and code.isdigit()


def test_code_avoids_taken_values():
    taken = set()
    for _ in range(200):
        code = generate_code(lambda c: c in taken)
        assert code not in taken
        taken.add(code)


def test_raises_when_every_code_is_taken():
    with pytest.raises(RuntimeError):
        generate_code(lambda c: True, length=2)
