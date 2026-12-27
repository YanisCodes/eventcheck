from app.core.rate_limit import SlidingWindowLimiter


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def test_limiter_blocks_after_max_calls_then_recovers():
    clock = FakeClock()
    limiter = SlidingWindowLimiter(max_calls=3, window_seconds=60, clock=clock)

    assert [limiter.hit("ip") for _ in range(3)] == [0, 0, 0]
    assert limiter.hit("ip") == 60  # 4e appel refusé : attendre 60 s

    clock.now += 30
    assert limiter.hit("ip") == 30  # toujours bloqué, plus que 30 s
    clock.now += 31
    assert limiter.hit("ip") == 0  # fenêtre glissée : de nouveau autorisé


def test_limiter_keys_are_independent():
    limiter = SlidingWindowLimiter(max_calls=1, window_seconds=60, clock=FakeClock())
    assert limiter.hit("1.1.1.1:/auth/login") == 0
    assert limiter.hit("2.2.2.2:/auth/login") == 0
    assert limiter.hit("1.1.1.1:/auth/register") == 0
    assert limiter.hit("1.1.1.1:/auth/login") > 0
