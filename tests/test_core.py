import pytest

from flaggery import exceptions
from flaggery.core import Rollout


def test_increase_buckets(flaggery):
    ids = flaggery.increase_buckets(4)
    ids += flaggery.increase_buckets(2)
    assert ids == [1, 2, 3, 4, 5, 6]

    with pytest.raises(exceptions.ValidationError):
        flaggery.increase_buckets(3)
    # TODO: verify that rollouts are affected


def test_add_subject(flaggery):
    with pytest.raises(exceptions.NoBuckets):
        flaggery.add_subject(10, 1)

    ids = flaggery.increase_buckets(2)
    assert flaggery.add_subject(10, 1) == ids[0]
    assert flaggery.add_subject(20, 2) == ids[1]

    with pytest.raises(exceptions.SubjectExists):
        flaggery.add_subject(20, 2)


def test_get_bucket_weight(flaggery):
    ids = flaggery.increase_buckets(2)
    flaggery.add_subject(10, 1)
    flaggery.add_subject(20, 2)
    flaggery.add_subject(30, 3)
    flaggery.add_subject(40, 4)

    with pytest.raises(exceptions.BucketNotFound):
        flaggery.get_bucket_weight(3)

    assert flaggery.get_bucket_weight(ids[0]) == 1 + 3
    assert flaggery.get_bucket_weight(ids[1]) == 2 + 4


def test_add_feature(flaggery):
    flaggery.add_feature("foobar")
    with pytest.raises(exceptions.FeatureExists):
        flaggery.add_feature("foobar")


def test_add_variant(flaggery):
    with pytest.raises(exceptions.FeatureNotFound):
        flaggery.add_variant("A", "foobar")

    flaggery.add_feature("foobar")
    flaggery.add_variant("A", "foobar")
    flaggery.add_variant("B", "foobar")

    with pytest.raises(exceptions.VariantExists):
        flaggery.add_variant("A", "foobar")


def test_list_feature_variants(flaggery):
    with pytest.raises(exceptions.FeatureNotFound):
        flaggery.list_feature_variants("foobar")
    flaggery.add_feature("foobar")
    flaggery.add_variant("A", "foobar")
    flaggery.add_variant("B", "foobar")
    assert set(flaggery.list_feature_variants("foobar")) == {"A", "B"}


def test_list_features(flaggery):
    assert flaggery.list_features() == []
    flaggery.add_feature("foobar")
    flaggery.add_feature("barfoo")
    assert set(flaggery.list_features()) == {"foobar", "barfoo"}


def test_add_rollout(flaggery):
    with pytest.raises(exceptions.FeatureNotFound):
        flaggery.add_rollout("A", "foobar")

    flaggery.add_feature("foobar")

    with pytest.raises(exceptions.VariantNotFound):
        flaggery.add_rollout("A", "foobar")

    flaggery.add_variant("A", "foobar")
    flaggery.add_variant("B", "foobar")
    flaggery.add_rollout("A", "foobar")

    with pytest.raises(exceptions.RolloutExists):
        flaggery.add_rollout("B", "foobar")


def test_set_rollout_proportion(flaggery):
    flaggery.increase_buckets(10)
    total_weight = 0
    for i in range(100):
        w = (i % 5) + 1
        total_weight += w
        flaggery.add_subject(i, w)
    flaggery.increase_buckets(10)

    with pytest.raises(exceptions.FeatureNotFound):
        flaggery.set_rollout_proportion("foobar", 0.25)

    flaggery.add_feature("foobar")

    with pytest.raises(exceptions.RolloutNotFound):
        flaggery.set_rollout_proportion("foobar", 0.25)

    flaggery.add_variant("A", "foobar")
    flaggery.add_rollout("A", "foobar")

    with pytest.raises(exceptions.InvalidRolloutProportion) as exc:
        flaggery.set_rollout_proportion("foobar", -1.0)
    assert exc.value.reason == exceptions.InvalidRolloutProportion.Reason.RANGE

    with pytest.raises(exceptions.InvalidRolloutProportion) as exc:
        flaggery.set_rollout_proportion("foobar", 0.0)
    assert exc.value.reason == exceptions.InvalidRolloutProportion.Reason.EQUAL

    with pytest.raises(exceptions.InvalidRolloutProportion) as exc:
        flaggery.set_rollout_proportion("foobar", 0.42)
    assert exc.value.reason == exceptions.InvalidRolloutProportion.Reason.PRECISION

    flaggery.set_rollout_proportion("foobar", 0.75)
    with flaggery.Session.begin() as session:
        roll = session.query(Rollout).filter(Rollout.id == 1).first()
        n_null_bucks = len([b for b in roll.buckets if b.weight == 0.0])
        assert abs(0.75 - roll.weight / total_weight) < 0.05
        assert n_null_bucks == 7

    flaggery.set_rollout_proportion("foobar", 0.25)
    with flaggery.Session.begin() as session:
        roll = session.query(Rollout).filter(Rollout.id == 1).first()
        n_null_bucks = len([b for b in roll.buckets if b.weight == 0.0])
        assert abs(0.25 - roll.weight / total_weight) < 0.05
        assert n_null_bucks == 2

    flaggery.set_rollout_proportion("foobar", 1.0)
    with flaggery.Session.begin() as session:
        roll = session.query(Rollout).filter(Rollout.id == 1).first()
        assert len(roll.buckets) == 20

    flaggery.set_rollout_proportion("foobar", 0.0)
    with flaggery.Session.begin() as session:
        roll = session.query(Rollout).filter(Rollout.id == 1).first()
        assert len(roll.buckets) == 0


def test_get_rollout(flaggery):
    flaggery.add_feature("foobar")
    flaggery.add_variant("A", "foobar")
    flaggery.add_rollout("A", "foobar")

    with flaggery.get_rollout("foobar") as roll:
        assert roll.variant.name == "A"
        assert roll.feature.name == "foobar"
        assert roll.proportion == 0.0

    with pytest.raises(exceptions.RolloutNotFound):
        with flaggery.get_rollout("currywurst"):
            pass
