import pytest
from stdlib import random


# Test randint
def test_randint():
    # Test valid range
    for _ in range(100):
        result = random.randint(1, 10)
        assert 1 <= result <= 10

    # Test invalid range
    with pytest.raises(ValueError):
        random.randint(10, 1)


# Test uniform
def test_uniform():
    # Test valid range
    for _ in range(100):
        result = random.uniform(1.0, 10.0)
        assert 1.0 <= result <= 10.0

    # Test invalid range
    with pytest.raises(ValueError):
        random.uniform(10.0, 1.0)


# Test choice
def test_choice():
    seq = ["apple", "banana", "cherry"]
    for _ in range(100):
        result = random.choice(seq)
        assert result in seq

    # Test empty sequence
    with pytest.raises(IndexError):
        random.choice([])


# Test shuffle
def test_shuffle():
    seq = [1, 2, 3, 4, 5]
    original = seq.copy()
    random.shuffle(seq)

    # Ensure the shuffled list has the same elements
    assert sorted(seq) == sorted(original)

    # Ensure the list is actually shuffled (probabilistic test)
    assert seq != original


# Test sample
def test_sample():
    population = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    k = 3

    for _ in range(100):
        result = random.sample(population, k)
        assert len(result) == k
        assert all(item in population for item in result)
        assert len(set(result)) == k  # Ensure no duplicates

    # Test k larger than population
    with pytest.raises(ValueError):
        random.sample(population, 20)


# Test seed reproducibility
def test_seed_reproducible():
    random.seed(12345)
    seq1 = [random.randint(0, 1000) for _ in range(20)]
    u1 = [random.uniform(-5.0, 5.0) for _ in range(10)]
    random.seed(12345)
    seq2 = [random.randint(0, 1000) for _ in range(20)]
    u2 = [random.uniform(-5.0, 5.0) for _ in range(10)]
    assert seq1 == seq2
    assert u1 == u2

    # String seed also works deterministically
    random.seed("hello")
    c1 = random.choice(["a", "b", "c", "d", "e"])
    random.seed("hello")
    c2 = random.choice(["a", "b", "c", "d", "e"])
    assert c1 == c2


# Test randint covers negative ranges and single-value ranges
def test_randint_edge_cases():
    assert random.randint(7, 7) == 7
    assert random.randint(-3, -3) == -3
    for _ in range(100):
        v = random.randint(-10, -1)
        assert -10 <= v <= -1


# Test random() is in [0.0, 1.0)
def test_random_unit_interval():
    for _ in range(200):
        v = random.random()
        assert 0.0 <= v < 1.0


# Run tests
if __name__ == "__main__":
    pytest.main()
