from research.dataset_factory.transport import classify_http

def test_http_retryability_is_explicit():
    assert classify_http(429) is True
    assert classify_http(503) is True
    assert classify_http(401) is False
    assert classify_http(403) is False
    assert classify_http(400) is False
