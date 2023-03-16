from datetime import datetime

import pytest
from tests.fixtures import next_year
from flaggery import exceptions
from flaggery.core import Rollout
from flaggery.db.models import Feature


def test_increase_buckets(flaggery):
    ids = flaggery.increase_buckets(4)
    ids += flaggery.increase_buckets(2)
    assert ids == [1, 2, 3, 4, 5, 6]

    with pytest.raises(exceptions.ValidationError):
        flaggery.increase_buckets(3)

    flaggery.add_feature("foobar")
    flaggery.add_variant("A", "foobar")
    flaggery.add_rollout("A", "foobar")
    flaggery.set_rollout_proportion("foobar", 0.4)

    flaggery.add_feature("curry")
    flaggery.add_disabling_variant("curry")
    flaggery.add_variant("B", "curry")
    groups = {"control": {"curry": "__DISABLE__"}, "exp": {"curry": "B"}}
    flaggery.add_abtest("t1", next_year(4, 1), next_year(4, 12), groups, [0.8, 0.2])

    new_ids = flaggery.increase_buckets(10)

    with flaggery.get_rollout("foobar") as roll:
        new_bucks_in = [b for b in roll.buckets if b.id in new_ids]
        assert len(new_bucks_in) == 10 * 0.4

    with flaggery.get_abtest("t1") as test:
        for grp in test.groups:
            new_bucks_in = [b for b in grp.buckets if b.id in new_ids]
            assert len(new_bucks_in) == 10 * grp.proportion


def test_add_subject(flaggery):
    with pytest.raises(exceptions.NoBuckets):
        flaggery.add_subject(10, 1)

    ids = flaggery.increase_buckets(2)
    assert flaggery.add_subject(10, 1) == ids[0]
    assert flaggery.add_subject(20, 2) == ids[1]

    with pytest.raises(exceptions.SubjectExists):
        flaggery.add_subject(20, 2)


def test_rm_subject(flaggery):
    with pytest.raises(exceptions.SubjectNotFound):
        flaggery.rm_subject(42)

    flaggery.increase_buckets(2)
    flaggery.add_subject(42, 3)
    flaggery.add_group("friends")
    flaggery.add_subject_to_group(42, "friends")
    flaggery.rm_subject(42)


def test_set_subject_weight(flaggery):
    with pytest.raises(exceptions.SubjectNotFound):
        flaggery.set_subject_weight(42, 1)

    flaggery.increase_buckets(2)
    flaggery.add_subject(42, 3)

    for weight in [-1, 1.2]:
        with pytest.raises(exceptions.ValidationError):
            flaggery.set_subject_weight(42, weight)

    flaggery.set_subject_weight(42, 5)
    with flaggery.get_subject(42) as sub:
        assert sub.weight == 5


def test_get_bucket_weight(flaggery):
    ids = flaggery.increase_buckets(2)
    flaggery.add_subject(10, 1)
    flaggery.add_subject(20, 2)
    flaggery.add_subject(30, 3)
    flaggery.add_subject(40, 4)

    with pytest.raises(exceptions.BucketNotFound):
        with flaggery.get_bucket(3):
            pass

    with flaggery.get_bucket(ids[0]) as buck:
        assert buck.weight == 1 + 3

    with flaggery.get_bucket(ids[1]) as buck:
        assert buck.weight == 2 + 4


def test_add_feature(flaggery):
    flaggery.add_feature("foobar")
    with pytest.raises(exceptions.FeatureExists):
        flaggery.add_feature("foobar")


def test_rm_feature(flaggery):
    with pytest.raises(exceptions.FeatureNotFound):
        flaggery.rm_feature("foobar")

    flaggery.add_feature("foobar")
    flaggery.rm_feature("foobar")

    flaggery.add_feature("foobar")
    flaggery.add_variant("A", "foobar")

    with pytest.raises(exceptions.FeatureHasChildren):
        flaggery.rm_feature("foobar")


def test_add_variant(flaggery):
    with pytest.raises(exceptions.FeatureNotFound):
        flaggery.add_variant("A", "foobar")

    flaggery.add_feature("foobar")
    flaggery.add_variant("A", "foobar", make_default=True)
    flaggery.add_variant("B", "foobar")

    with flaggery.Session.begin() as session:
        feat = session.query(Feature).first()
        assert feat.default_variant.name == "A"

    with pytest.raises(exceptions.VariantExists):
        flaggery.add_variant("A", "foobar")

    with pytest.raises(exceptions.ValidationError):
        flaggery.add_variant("__DISABLE__", "foobar")


def test_add_disabling_variant(flaggery):
    with pytest.raises(exceptions.FeatureNotFound):
        flaggery.add_disabling_variant("foobar")

    flaggery.add_feature("foobar")
    flaggery.add_disabling_variant("foobar", make_default=True)

    with pytest.raises(exceptions.VariantExists):
        flaggery.add_disabling_variant("foobar")

    with flaggery.Session.begin() as session:
        feat = session.query(Feature).first()
        assert feat.default_variant.name == "__DISABLE__"


def test_rm_variant(flaggery):
    with pytest.raises(exceptions.FeatureNotFound):
        flaggery.rm_variant("A", "foobar")

    flaggery.add_feature("foobar")

    with pytest.raises(exceptions.VariantNotFound):
        flaggery.rm_variant("A", "foobar")

    flaggery.add_variant("A", "foobar")
    flaggery.rm_variant("A", "foobar")

    flaggery.add_variant("A", "foobar", make_default=True)
    with pytest.raises(exceptions.VariantIsUsed) as error:
        flaggery.rm_variant("A", "foobar")
    assert error.value.reason == exceptions.VariantIsUsed.Reason.DEFAULT

    flaggery.add_disabling_variant("foobar", make_default=True)
    flaggery.add_rollout("A", "foobar")
    with pytest.raises(exceptions.VariantIsUsed) as error:
        flaggery.rm_variant("A", "foobar")
    assert error.value.reason == exceptions.VariantIsUsed.Reason.ROLLOUT
    flaggery.set_rollout_variant("__DISABLE__", "foobar")

    flaggery.add_group("friends")
    flaggery.add_group_override("friends", "foobar", "A")
    with pytest.raises(exceptions.VariantIsUsed) as error:
        flaggery.rm_variant("A", "foobar")
    assert error.value.reason == exceptions.VariantIsUsed.Reason.GROUP
    flaggery.rm_group("friends")

    groups = {"control": {"foobar": "__DISABLE__"}, "g1": {"foobar": "A"}}
    flaggery.add_abtest("t1", next_year(4, 1), next_year(4, 12), groups, [0.5, 0.5])
    with pytest.raises(exceptions.VariantIsUsed) as error:
        flaggery.rm_variant("A", "foobar")
    assert error.value.reason == exceptions.VariantIsUsed.Reason.AB_TEST


def test_get_feature(flaggery):
    with pytest.raises(exceptions.FeatureNotFound):
        with flaggery.get_feature("foobar"):
            pass

    flaggery.add_feature("foobar")
    flaggery.add_variant("A", "foobar")
    flaggery.add_variant("B", "foobar", make_default=True)

    with flaggery.get_feature("foobar") as feat:
        assert {v.name for v in feat.variants} == {"A", "B"}
        assert feat.default_variant.name == "B"


def test_set_default_variant(flaggery):
    with pytest.raises(exceptions.FeatureNotFound):
        flaggery.set_default_feature_variant("foobar", "B")

    flaggery.add_feature("foobar")
    flaggery.add_variant("A", "foobar", make_default=True)

    with pytest.raises(exceptions.VariantNotFound):
        flaggery.set_default_feature_variant("foobar", "B")

    flaggery.add_variant("B", "foobar")
    flaggery.set_default_feature_variant("foobar", "B")

    with flaggery.get_feature("foobar") as feat:
        assert feat.default_variant.name == "B"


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


def test_set_rollout_variant(flaggery):
    with pytest.raises(exceptions.FeatureNotFound):
        flaggery.set_rollout_variant("A", "foobar")

    flaggery.add_feature("foobar")
    flaggery.add_variant("A", "foobar")
    flaggery.add_variant("B", "foobar")

    with pytest.raises(exceptions.RolloutNotFound):
        flaggery.set_rollout_variant("A", "foobar")

    flaggery.add_rollout("A", "foobar")
    flaggery.set_rollout_variant("B", "foobar")


def test_set_rollout_proportion(flaggery):
    flaggery.increase_buckets(10)
    total_weight = 0
    for i in range(100):
        weight = (i % 5) + 1
        total_weight += weight
        flaggery.add_subject(i, weight)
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

    with pytest.raises(exceptions.FeatureNotFound):
        with flaggery.get_rollout("currywurst"):
            pass

    flaggery.add_feature("currywurst")

    with pytest.raises(exceptions.RolloutNotFound):
        with flaggery.get_rollout("currywurst"):
            pass


def test_add_group(flaggery):
    flaggery.add_group("friends")

    with pytest.raises(exceptions.GroupExists):
        flaggery.add_group("friends")


def test_add_subject_to_group(flaggery):
    with pytest.raises(exceptions.GroupNotFound):
        flaggery.add_subject_to_group(42, "friends")

    flaggery.add_group("friends")

    with pytest.raises(exceptions.SubjectNotFound):
        flaggery.add_subject_to_group(42, "friends")

    flaggery.increase_buckets(2)
    flaggery.add_subject(42, 2)
    flaggery.add_subject(13, 1)

    flaggery.add_subject_to_group(42, "friends")
    flaggery.add_subject_to_group(13, "friends")

    with pytest.raises(exceptions.SubjectAlreadyInGroup):
        flaggery.add_subject_to_group(42, "friends")

    flaggery.add_group("family")
    flaggery.add_subject_to_group(42, "family")

    with flaggery.get_subject(42) as sub:
        assert {grp.name for grp in sub.groups} == {"friends", "family"}

    with flaggery.get_group("friends") as grp:
        assert {sub.id for sub in grp.subjects} == {42, 13}


def test_rm_subject_from_group(flaggery):
    with pytest.raises(exceptions.GroupNotFound):
        flaggery.rm_subject_from_group(42, "friends")

    flaggery.add_group("friends")
    flaggery.add_group("family")

    with pytest.raises(exceptions.SubjectNotFound):
        flaggery.rm_subject_from_group(42, "friends")

    flaggery.increase_buckets(2)
    flaggery.add_subject(42, 2)

    with pytest.raises(exceptions.SubjectNotInGroup):
        flaggery.rm_subject_from_group(42, "friends")

    flaggery.add_subject_to_group(42, "friends")
    flaggery.add_subject_to_group(42, "family")
    flaggery.rm_subject_from_group(42, "friends")

    with flaggery.get_subject(42) as sub:
        assert {grp.name for grp in sub.groups} == {"family"}


def test_add_group_override(flaggery):
    with pytest.raises(exceptions.GroupNotFound):
        flaggery.add_group_override("friends", "foobar", "A")

    flaggery.add_group("friends")

    with pytest.raises(exceptions.FeatureNotFound):
        flaggery.add_group_override("friends", "foobar", "A")

    flaggery.add_feature("foobar")

    with pytest.raises(exceptions.VariantNotFound):
        flaggery.add_group_override("friends", "foobar", "A")

    flaggery.add_variant("A", "foobar")
    flaggery.add_group_override("friends", "foobar", "A")

    with flaggery.get_group("friends") as grp:
        assert {v.feature.name: v.name for v in grp.variants} == {"foobar": "A"}


def test_rm_group_override(flaggery):
    with pytest.raises(exceptions.GroupNotFound):
        flaggery.rm_group_override("friends", "foobar")

    flaggery.add_group("friends")

    with pytest.raises(exceptions.FeatureNotFound):
        flaggery.rm_group_override("friends", "foobar")

    flaggery.add_feature("foobar")
    flaggery.add_variant("A", "foobar")
    flaggery.add_feature("curry")
    flaggery.add_variant("B", "curry")

    flaggery.rm_group_override("friends", "foobar")

    flaggery.add_group_override("friends", "foobar", "A")
    flaggery.add_group_override("friends", "curry", "B")
    flaggery.rm_group_override("friends", "foobar")

    with flaggery.get_group("friends") as grp:
        assert {v.feature.name: v.name for v in grp.variants} == {"curry": "B"}


def test_rm_group(flaggery):
    with pytest.raises(exceptions.GroupNotFound):
        flaggery.rm_group("friends")

    flaggery.add_group("friends")
    flaggery.add_feature("foobar")
    flaggery.add_variant("A", "foobar")
    flaggery.add_group_override("friends", "foobar", "A")

    flaggery.increase_buckets(2)
    flaggery.add_subject(42, 2)
    flaggery.add_subject_to_group(42, "friends")

    flaggery.rm_group("friends")

    with flaggery.get_subject(42) as sub:
        assert sub.groups == []


def test_add_abtest(flaggery):
    flaggery.increase_buckets(10)
    total_weight = 0
    for i in range(100):
        weight = (i % 5) + 1
        total_weight += weight
        flaggery.add_subject(i, weight)
    flaggery.increase_buckets(10)

    groups = {
        "control": {"foobar": "__DISABLE__"},
        "g1": {"foobar": "A", "curry": "__DISABLE__"},
        "g2": {"foobar": "B", "curry": "default"},
    }

    with pytest.raises(exceptions.FeatureNotFound):
        flaggery.add_abtest("t1", next_year(4, 1), next_year(4, 12), groups, [0.5, 0.3, 0.2])

    flaggery.add_feature("foobar")
    flaggery.add_feature("curry")

    with pytest.raises(exceptions.VariantNotFound):
        flaggery.add_abtest("t1", next_year(4, 1), next_year(4, 12), groups, [0.5, 0.3, 0.2])

    flaggery.add_disabling_variant("foobar")
    flaggery.add_disabling_variant("curry")
    flaggery.add_variant("A", "foobar")
    flaggery.add_variant("B", "foobar")
    flaggery.add_variant("default", "curry")

    with pytest.raises(exceptions.ValidationError):
        flaggery.add_abtest("t1", next_year(4, 1), next_year(4, 12), groups, [0.5, 0.3])

    with pytest.raises(exceptions.ValidationError):
        flaggery.add_abtest("t1", next_year(4, 1), next_year(4, 12), groups, [0.5, 0.3, 0.1, 0.1])

    with pytest.raises(exceptions.ValidationError):
        flaggery.add_abtest("t1", next_year(4, 1), next_year(4, 12), groups, [0.5, 0.3, 0.3])

    with pytest.raises(exceptions.ValidationError):
        flaggery.add_abtest("t1", next_year(4, 1), next_year(4, 12), groups, [0.5, 0.3, 0.1])

    with pytest.raises(exceptions.ValidationError):
        flaggery.add_abtest("t1", next_year(4, 1), next_year(4, 12), groups, [0.5, 0.3, 0.2])

    groups["control"]["curry"] = "__DISABLE__"

    with pytest.raises(exceptions.ValidationError):
        flaggery.add_abtest("t1", datetime(2022, 4, 1), datetime(2022, 4, 12), groups, [0.5, 0.3, 0.2])

    with pytest.raises(exceptions.ValidationError):
        flaggery.add_abtest("t1", next_year(4, 12), next_year(4, 12), groups, [0.5, 0.3, 0.2])

    flaggery.add_abtest("t1", next_year(4, 1), next_year(4, 12), groups, [0.5, 0.3, 0.2])

    with pytest.raises(exceptions.AbTestExists):
        flaggery.add_abtest("t1", next_year(4, 1), next_year(4, 12), groups, [0.5, 0.3, 0.2])

    with pytest.raises(exceptions.ValidationError):
        flaggery.add_abtest("t2", next_year(4, 6), next_year(4, 18), groups, [0.5, 0.3, 0.2])

    with flaggery.get_abtest("t1") as test:
        for grp in test.groups:
            assert abs(grp.proportion - grp.weight / total_weight) < 0.01
            assert len([b for b in grp.buckets if b.weight == 0.0]) == grp.proportion * 10


def test_get_subject_variants(flaggery):
    flaggery.increase_buckets(4)

    with pytest.raises(exceptions.SubjectNotFound):
        flaggery.get_subject_variants(42)

    flaggery.add_subject(42, 2)

    assert flaggery.get_subject_variants(42) == {}

    flaggery.add_feature("foobar")
    flaggery.add_variant("F1", "foobar")
    flaggery.add_rollout("F1", "foobar")

    assert flaggery.get_subject_variants(42) == {}

    flaggery.add_disabling_variant("foobar", make_default=True)
    flaggery.add_variant("F2", "foobar")

    flaggery.add_group("friends")
    flaggery.add_group_override("friends", "foobar", "F2")

    assert flaggery.get_subject_variants(42) == {"foobar": "__DISABLE__"}

    flaggery.add_subject_to_group(42, "friends")

    assert flaggery.get_subject_variants(42) == {"foobar": "F2"}

    flaggery.set_rollout_proportion("foobar", 1.0)

    assert flaggery.get_subject_variants(42) == {"foobar": "F2"}

    flaggery.rm_subject_from_group(42, "friends")

    assert flaggery.get_subject_variants(42) == {"foobar": "F1"}

    flaggery.set_rollout_variant("__DISABLE__", "foobar")

    assert flaggery.get_subject_variants(42) == {"foobar": "__DISABLE__"}

    groups = {"control": {"foobar": "F1"}, "g1": {"foobar": "F1"}}
    flaggery.add_abtest("t1", next_year(4, 1), next_year(4, 12), groups, [0.5, 0.5])

    assert flaggery.get_subject_variants(42) == {"foobar": "__DISABLE__"}
