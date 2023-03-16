from starlette.testclient import TestClient

from flaggery import exceptions as exc
from tests.fixtures import next_year


def test_no_buckets(client: TestClient):
    rv = client.get("/v1/buckets")
    assert rv.json()["exception"]["name"] == exc.NoBuckets.__name__
    assert rv.status_code == 500

    rv = client.post("/v1/subjects/42?weight=2")
    assert rv.json()["exception"]["name"] == exc.NoBuckets.__name__
    assert rv.status_code == 500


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


def test_get_buckets(client: TestClient):
    rv = client.get("/v1/buckets")
    assert rv.json() == {
        "total_buckets": 4,
        "total_weight": 2,
        "buckets": [
            {"id": 1, "weight": 2},
            {"id": 2, "weight": 0},
            {"id": 3, "weight": 0},
            {"id": 4, "weight": 0},
        ],
    }


def test_rm_subject(client: TestClient):
    rv = client.delete("/v1/subjects/32")
    assert rv.json()["exception"]["name"] == exc.SubjectNotFound.__name__
    assert rv.status_code == 404

    client.post("/v1/subjects/32?weight=3")

    rv = client.delete("/v1/subjects/32")
    assert rv.json() == {"success": True}


def test_set_subject_weight(client: TestClient):
    rv = client.put("/v1/subjects/32?weight=2")
    assert rv.json()["exception"]["name"] == exc.SubjectNotFound.__name__
    assert rv.status_code == 404

    rv = client.put("/v1/subjects/42?weight=5")
    assert rv.json() == {"success": True}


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


def test_rm_variant(client: TestClient):
    rv = client.delete("/v1/features/foobar/variants/xyz")
    assert rv.json()["exception"]["name"] == exc.VariantNotFound.__name__
    assert rv.status_code == 404

    client.post("/v1/features/foobar/variants/xyz")

    rv = client.delete("/v1/features/foobar/variants/xyz")
    assert rv.json() == {"success": True}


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


def test_get_rollout(client: TestClient):
    rv = client.get("/v1/features/foobar/rollout")
    assert rv.json() == {
        "feature": "foobar",
        "variant": "__DISABLE__",
        "proportion": 0.0,
        "effective_weight": 0,
        "buckets": [],
    }

    rv = client.get("/v1/features/curry/rollout")
    assert rv.json()["exception"]["name"] == exc.FeatureNotFound.__name__
    assert rv.status_code == 404

    client.post("/v1/features/curry")
    rv = client.get("/v1/features/curry/rollout")
    assert rv.json()["exception"]["name"] == exc.RolloutNotFound.__name__
    assert rv.status_code == 404


def test_update_rollout(client: TestClient):
    rv = client.put("/v1/features/foobar/rollout?variant=abc&proportion=0.7")
    assert rv.json() == {"success": True}

    rv = client.put("/v1/features/wurst/rollout?variant=xyz&proportion=0.7")
    assert rv.json()["exception"]["name"] == exc.FeatureNotFound.__name__
    assert rv.status_code == 404

    rv = client.put("/v1/features/curry/rollout?variant=xyz&proportion=0.7")
    assert rv.json()["exception"]["name"] == exc.RolloutNotFound.__name__
    assert rv.status_code == 404

    rv = client.put("/v1/features/foobar/rollout?variant=xyz&proportion=0.7")
    assert rv.json()["exception"]["name"] == exc.VariantNotFound.__name__
    assert rv.status_code == 404

    for prop in [1.2, -0.3, 0.7]:
        rv = client.put(f"/v1/features/foobar/rollout?variant=abc&proportion={prop}")
        assert rv.json()["exception"]["name"] == exc.InvalidRolloutProportion.__name__
        assert rv.status_code == 400


def test_add_group(client: TestClient):
    rv = client.post("/v1/groups/friends")
    assert rv.json() == {"success": True}

    rv = client.post("/v1/groups/friends")
    assert rv.json()["exception"]["name"] == exc.GroupExists.__name__
    assert rv.status_code == 400


def test_add_subject_to_group(client: TestClient):
    rv = client.post("/v1/groups/friends/subjects/42")
    assert rv.json() == {"success": True}

    rv = client.post("/v1/groups/family/subjects/42")
    assert rv.json()["exception"]["name"] == exc.GroupNotFound.__name__
    assert rv.status_code == 404

    rv = client.post("/v1/groups/friends/subjects/32")
    assert rv.json()["exception"]["name"] == exc.SubjectNotFound.__name__
    assert rv.status_code == 404


def test_get_subject(client: TestClient):
    rv = client.get("/v1/subjects/32")
    assert rv.json()["exception"]["name"] == exc.SubjectNotFound.__name__
    assert rv.status_code == 404

    rv = client.get("/v1/subjects/42")
    assert rv.json() == {"id": 42, "weight": 5, "bucket": 1, "groups": ["friends"]}


def test_rm_subject_from_group(client: TestClient):
    rv = client.delete("/v1/groups/friends/subjects/42")
    assert rv.json() == {"success": True}

    rv = client.delete("/v1/groups/family/subjects/42")
    assert rv.json()["exception"]["name"] == exc.GroupNotFound.__name__
    assert rv.status_code == 404

    rv = client.delete("/v1/groups/friends/subjects/32")
    assert rv.json()["exception"]["name"] == exc.SubjectNotFound.__name__
    assert rv.status_code == 404

    rv = client.delete("/v1/groups/friends/subjects/42")
    assert rv.json()["exception"]["name"] == exc.SubjectNotInGroup.__name__
    assert rv.status_code == 400


def test_add_group_override(client: TestClient):
    rv = client.post("/v1/groups/friends/overrides/foobar?variant=abc")
    assert rv.json() == {"success": True}

    rv = client.post("/v1/groups/friends/overrides/foobar?variant=xyz")
    assert rv.json()["exception"]["name"] == exc.VariantNotFound.__name__
    assert rv.status_code == 404

    rv = client.post("/v1/groups/friends/overrides/wurst?variant=xyz")
    assert rv.json()["exception"]["name"] == exc.FeatureNotFound.__name__
    assert rv.status_code == 404

    rv = client.post("/v1/groups/family/overrides/wurst?variant=xyz")
    assert rv.json()["exception"]["name"] == exc.GroupNotFound.__name__
    assert rv.status_code == 404

    rv = client.post("/v1/groups/friends/overrides/foobar?variant=__DISABLE__")
    assert rv.json() == {"success": True}


def test_get_group(client: TestClient):
    rv = client.get("/v1/groups/family")
    assert rv.json()["exception"]["name"] == exc.GroupNotFound.__name__
    assert rv.status_code == 404

    client.post("/v1/subjects/13?weight=1")
    client.post("/v1/groups/friends/subjects/13")
    rv = client.get("/v1/groups/friends")
    assert rv.json() == {"group_name": "friends", "subjects": [13], "overrides": {"foobar": "__DISABLE__"}}


def test_rm_group_override(client: TestClient):
    rv = client.delete("/v1/groups/friends/overrides/foobar")
    assert rv.json() == {"success": True}

    rv = client.delete("/v1/groups/friends/overrides/foobar")
    assert rv.json() == {"success": True}

    rv = client.delete("/v1/groups/friends/overrides/wurst")
    assert rv.json()["exception"]["name"] == exc.FeatureNotFound.__name__
    assert rv.status_code == 404

    rv = client.delete("/v1/groups/family/overrides/foobar")
    assert rv.json()["exception"]["name"] == exc.GroupNotFound.__name__
    assert rv.status_code == 404


def test_remove_group(client: TestClient):
    rv = client.delete("/v1/groups/friends")
    assert rv.json() == {"success": True}

    rv = client.delete("/v1/groups/friends")
    assert rv.json()["exception"]["name"] == exc.GroupNotFound.__name__
    assert rv.status_code == 404


def test_get_subject_flags(client: TestClient):
    rv = client.get("/v1/subjects/42/flags")
    assert rv.json() == {"flags": {"foobar": "abc"}}

    rv = client.get("/v1/subjects/32/flags")
    assert rv.json()["exception"]["name"] == exc.SubjectNotFound.__name__
    assert rv.status_code == 404


def test_add_ab_test(client: TestClient):
    rv = client.post(
        "/v1/abtests",
        json={
            "test": {
                "name": "t1",
                "start": next_year(4, 1).strftime("%Y-%m-%d"),
                "end": next_year(4, 12).strftime("%Y-%m-%d"),
                "groups": [
                    {"name": "control", "proportion": 0.8, "variants": {"foobar": "__DISABLE__"}},
                    {"name": "exp", "proportion": 0.2, "variants": {"foobar": "abc"}},
                ],
            }
        },
    )
    assert rv.json() == {"success": True}


def test_get_ab_test(client: TestClient):
    rv = client.get("/v1/abtests/t2")
    assert rv.json()["exception"]["name"] == exc.AbTestNotFound.__name__
    assert rv.status_code == 404

    rv = client.get("/v1/abtests/t1")
    assert rv.json() == {
        "test": {
            "name": "t1",
            "start": next_year(4, 1).strftime("%Y-%m-%d"),
            "end": next_year(4, 12).strftime("%Y-%m-%d"),
            "groups": [
                {
                    "name": "control",
                    "proportion": 0.8,
                    "variants": {"foobar": "__DISABLE__"},
                    "buckets": [1, 3],
                    "effective_weight": 5,
                },
                {
                    "name": "exp",
                    "proportion": 0.2,
                    "variants": {"foobar": "abc"},
                    "buckets": [2, 4],
                    "effective_weight": 1,
                },
            ],
        }
    }
