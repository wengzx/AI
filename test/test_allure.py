import pytest

def add(x, y):
    return x + y

class TestAdd:
    def test_add_positive(self):
        assert add(3, 4) == 7

    def test_add_negative(self):
        assert add(-3, 4) == 1

    def test_add_zero(self):
        assert add(0, 0) == 0