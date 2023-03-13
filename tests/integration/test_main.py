from starlette.testclient import TestClient

from flaggery import exceptions as exc


def test_increase_buckets(client: TestClient):
    rv = client.put("/v1/buckets?amount=4")
    assert rv.json() == {"bucket_ids": [1, 2, 3, 4]}

    rv = client.put("/v1/buckets?amount=3")
    assert rv.json()["exception"]["name"] == exc.ValidationError.__name__
    assert rv.status_code == 400


def test_add_subject(client: TestClient):
    rv = client.post("/v1/subjects/42?weight=2")
    assert rv.json() == {"subject_id": 42, "weight": 2, "bucket_id": 1}

    rv = client.post("/v1/subjects/42?weight=2")
    assert rv.json()["exception"]["name"] == exc.SubjectExists.__name__
    assert rv.status_code == 400

    rv = client.post("/v1/subjects/32?weight=-1")
    assert rv.json()["exception"]["name"] == exc.ValidationError.__name__
    assert rv.status_code == 400


def test_add_feature(client: TestClient):
    rv = client.post("/v1/features/foobar")
    assert rv.json() == {"success": True}

    rv = client.post("/v1/features/foobar")
    assert rv.json()["exception"]["name"] == exc.FeatureExists.__name__
    assert rv.status_code == 400


def test_add_disabling_variant(client: TestClient):
    rv = client.post("/v1/features/foobar/disabling_variant")
    assert rv.json() == {"success": True}

    rv = client.post("/v1/features/foobar/disabling_variant")
    assert rv.json()["exception"]["name"] == exc.VariantExists.__name__
    assert rv.status_code == 400

    rv = client.post("/v1/features/curry/disabling_variant")
    assert rv.json()["exception"]["name"] == exc.FeatureNotFound.__name__
    assert rv.status_code == 404


def test_add_variant(client: TestClient):
    rv = client.post("/v1/features/foobar/variants/abc")
    assert rv.json() == {"success": True}

    rv = client.post("/v1/features/foobar/variants/abc")
    assert rv.json()["exception"]["name"] == exc.VariantExists.__name__
    assert rv.status_code == 400

    rv = client.post("/v1/features/curry/variants/abc")
    assert rv.json()["exception"]["name"] == exc.FeatureNotFound.__name__
    assert rv.status_code == 404


def test_set_default_variant(client: TestClient):
    rv = client.put("/v1/features/foobar/default_variant/abc")
    assert rv.json() == {"success": True}

    rv = client.put("/v1/features/foobar/default_variant/xyz")
    assert rv.json()["exception"]["name"] == exc.VariantNotFound.__name__
    assert rv.status_code == 404

    rv = client.put("/v1/features/curry/default_variant/abc")
    assert rv.json()["exception"]["name"] == exc.FeatureNotFound.__name__
    assert rv.status_code == 404


def test_get_feature(client: TestClient):
    rv = client.get("/v1/features/foobar")
    assert rv.json() == {"feature_name": "foobar", "variants": ["__DISABLE__", "abc"], "default_variant": "abc"}


def test_get_features(client: TestClient):
    rv = client.get("/v1/features")
    assert rv.json() == {"features": ["foobar"]}


def test_add_rollout(client: TestClient):
    rv = client.post("/v1/features/curry/rollout?variant=xyz")
    assert rv.json()["exception"]["name"] == exc.FeatureNotFound.__name__
    assert rv.status_code == 404

    rv = client.post("/v1/features/foobar/rollout?variant=xyz")
    assert rv.json()["exception"]["name"] == exc.VariantNotFound.__name__
    assert rv.status_code == 404

    rv = client.post("/v1/features/foobar/rollout?variant=__DISABLE__")
    assert rv.json() == {"success": True}

    rv = client.post("/v1/features/foobar/rollout?variant=abc")
    assert rv.json()["exception"]["name"] == exc.RolloutExists.__name__
    assert rv.status_code == 400
