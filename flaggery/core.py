import math
from contextlib import contextmanager
from typing import List, Dict

from sqlalchemy import Engine
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from flaggery.db_models import Bucket, Subject, Rollout, Feature, Variant, Group
from flaggery import exceptions as exc
from flaggery import utils


class Flaggery:

    def __init__(self, engine: Engine):
        self.engine = engine
        self.Session = sessionmaker(engine)

    def get_subject_variants(self, sub_id: int) -> Dict[str, str]:
        with self.Session.begin() as session:
            if sub := session.query(Subject).filter(Subject.id == sub_id):
                defaults = session.query(Feature).filter(Feature.default_variant_id).all()
                return utils.append_dicts(
                    {feat.name: feat.default_variant.name for feat in defaults},
                    {feat.name: var.name for feat, var in sub.variant_map.items()}
                )
            else:
                raise exc.SubjectNotFound(sub_id)

    def add_subject(self, sub_id: int, weight: int) -> int:
        try:
            with self.Session.begin() as session:
                buk = session.query(Bucket).order_by(Bucket.weight).first()
                if buk:
                    sub = Subject(id=sub_id, weight=weight, bucket_id=buk.id)
                    session.add(sub)
                    return buk.id
                else:
                    raise exc.NoBuckets("Please increase buckets before adding new subjects")
        except IntegrityError:
            raise exc.SubjectExists(sub_id)

    @contextmanager
    def get_subject(self, sub_id: int) -> Subject:
        with self.Session.begin() as session:
            if sub := session.query(Subject).filter(Subject.id == sub_id).first():
                yield sub
            else:
                raise exc.SubjectNotFound(sub_id)

    def get_bucket_weight(self, buk_id: int) -> int:
        with self.Session.begin() as session:
            if buk := session.query(Bucket).filter(Bucket.id == buk_id).first():
                return buk.weight
            else:
                raise exc.BucketNotFound(buk_id)

    def increase_buckets(self, amount: int = 2) -> List[int]:
        if amount % 2 != 0:
            raise exc.ValidationError("Buckets must be increased in even amounts")
        with self.Session.begin() as session:
            next_id = session.query(func.max(Bucket.id) + 1).first()[0] or 1
            buckets = [Bucket(id=i) for i in range(next_id, next_id + amount)]
            for roll in session.query(Rollout).all():
                active = buckets if roll.proportion >= 1.0 else buckets[:math.floor(roll.proportion * amount)]
                roll.buckets += active
            session.add_all(buckets)
            return [b.id for b in buckets]

    def add_feature(self, name: str):
        try:
            with self.Session.begin() as session:
                feat = Feature(name=name)
                session.add(feat)
        except IntegrityError:
            raise exc.FeatureExists(name)

    def add_disabling_variant(self, feature_name: str, make_default: bool = False):
        self.add_variant("__DISABLE__", feature_name, make_default, disable=True)

    def add_variant(self, variant_name: str, feature_name: str, make_default: bool = False, disable: bool = False):
        try:
            with self.Session.begin() as session:
                if feat := session.query(Feature).filter(Feature.name == feature_name).first():
                    var = Variant(disable=disable, name=variant_name, feature_id=feat.id)
                    session.add(var)
                    if make_default:
                        feat.default_variant = var
                else:
                    raise exc.FeatureNotFound(feature_name)
        except IntegrityError:
            raise exc.VariantExists(f"Feature '{feature_name}' already has a variant named '{variant_name}'")

    @contextmanager
    def get_feature(self, feature_name: str) -> Feature:
        with self.Session.begin() as session:
            if feat := session.query(Feature).filter(Feature.name == feature_name).first():
                yield feat
            else:
                raise exc.FeatureNotFound(feature_name)

    def list_features(self) -> List[str]:
        with self.Session.begin() as session:
            return [f.name for f in session.query(Feature).all()]

    def set_default_feature_variant(self, feature_name: str, variant_name: str):
        try:
            with self.Session.begin() as session:
                if feat := session.query(Feature).filter(Feature.name == feature_name).first():
                    for var in feat.variants:
                        if var.name == variant_name:
                            feat.default_variant = var
                            break
                    else:
                        raise exc.InvalidDefaultVariant(feature_name, variant_name)
                else:
                    raise exc.FeatureNotFound(feature_name)
        except IntegrityError:
            raise exc.VariantExists(f"Feature '{feature_name}' already has a variant named '{variant_name}'")

    def add_rollout(self, variant_name: str, feature_name: str):
        try:
            with self.Session.begin() as session:
                if var := session.query(Variant) \
                        .filter(Variant.name == variant_name) \
                        .filter(Variant.feature.has(name=feature_name)) \
                        .first():
                    roll = Rollout(variant_id=var.id, feature_id=var.feature_id)
                    session.add(roll)
                else:
                    if session.query(Feature).filter(Feature.name == feature_name).first():
                        raise exc.VariantNotFound(variant_name, feature_name)
                    else:
                        raise exc.FeatureNotFound(feature_name)
        except IntegrityError:
            raise exc.RolloutExists(f"A rollout of feature '{feature_name}' already exists")

    @contextmanager
    def get_rollout(self, feature_name: str) -> Rollout:
        with self.Session.begin() as session:
            if roll := session.query(Rollout).filter(Rollout.feature.has(name=feature_name)).first():
                yield roll
            else:
                raise exc.RolloutNotFound(feature_name)

    def set_rollout_proportion(self, feature_name: str, proportion: float):
        with self.Session.begin() as session:
            if roll := session.query(Rollout).filter(Rollout.feature.has(name=feature_name)).first():
                prev = roll.proportion
                roll.proportion = proportion
                bucks = session.query(Bucket).all()
                total_weight = sum([b.weight for b in bucks])
                tgt_weight = math.floor(proportion * total_weight)
                if proportion >= 1.0:
                    roll.buckets = bucks
                elif proportion <= 0.0:
                    roll.buckets = []
                else:
                    null_bucks_in, null_bucks_out = [], []
                    for b in bucks:
                        if b.weight == 0.0:
                            (null_bucks_in if b in roll.buckets else null_bucks_out).append(b)
                            continue
                        if proportion > prev and b not in roll.buckets and roll.weight + b.weight <= tgt_weight:
                            roll.buckets.append(b)
                        if proportion < prev and b in roll.buckets and roll.weight - b.weight >= tgt_weight:
                            roll.buckets.remove(b)
                    total_null_bucks = len(null_bucks_in) + len(null_bucks_out)
                    tgt_null_bucks = math.floor(proportion * total_null_bucks)
                    diff_null_bucks = tgt_null_bucks - len(null_bucks_in)
                    if diff_null_bucks > 0:
                        roll.buckets += null_bucks_out[:diff_null_bucks]
                    if diff_null_bucks < 0:
                        [roll.buckets.remove(b) for b in null_bucks_in[:abs(diff_null_bucks)]]
            else:
                if session.query(Feature).filter(Feature.name == feature_name).first():
                    raise exc.RolloutNotFound(feature_name)
                else:
                    raise exc.FeatureNotFound(feature_name)

    def add_group(self, group_name: str):
        try:
            with self.Session.begin() as session:
                grp = Group(name=group_name)
                session.add(grp)
        except IntegrityError:
            raise exc.GroupExists(group_name)

    @contextmanager
    def get_group(self, group_name: str) -> Group:
        with self.Session.begin() as session:
            if grp := session.query(Group).filter(Group.name == group_name).first():
                yield grp
            else:
                raise exc.GroupNotFound(group_name)

    def add_subject_to_group(self, sub_id: int, group_name: str):
        with self.Session.begin() as session:
            if grp := session.query(Group).filter(Group.name == group_name).first():
                if sub := session.query(Subject).filter(Subject.id == sub_id).first():
                    if sub in grp.subjects:
                        raise exc.SubjectAlreadyInGroup(sub_id, group_name)
                    else:
                        grp.subjects.append(sub)
                else:
                    raise exc.SubjectNotFound(sub_id)
            else:
                raise exc.GroupNotFound(group_name)

    def add_group_override(self, group_name: str, feature_name: str, variant_name: str):
        with self.Session.begin() as session:
            if grp := session.query(Group).filter(Group.name == group_name).first():
                if var := session.query(Variant) \
                        .filter(Variant.name == variant_name) \
                        .filter(Variant.feature.has(name=feature_name)) \
                        .first():
                    grp.add_override(var)
                else:
                    if session.query(Feature).filter(Feature.name == feature_name).first():
                        raise exc.VariantNotFound(variant_name, feature_name)
                    else:
                        raise exc.FeatureNotFound(feature_name)
            else:
                raise exc.GroupNotFound(group_name)

    def rm_group(self, group_name: str):
        with self.Session.begin() as session:
            if grp := session.query(Group).filter(Group.name == group_name).first():
                session.delete(grp)
            else:
                raise exc.GroupNotFound(group_name)


# TODO: do not allow test on feature there is a partial rollout (neither 0 nor 100) (allow with force)
# TODO: do not allow rollout to become partial if feature is under test (allow with force)
# TODO: let abtest be paused
# TODO: handle removing feats, vars with ongoing rollout or abtest
