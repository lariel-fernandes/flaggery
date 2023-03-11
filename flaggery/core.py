import math
from contextlib import contextmanager
from datetime import datetime
from typing import Dict, List

from sqlalchemy import Column, Integer, String, Float, UniqueConstraint, ForeignKeyConstraint, Boolean, text
from sqlalchemy import Engine, ForeignKey, Table
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.hybrid import hybrid_property, hybrid_method
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import validates, relationship, sessionmaker
from sqlalchemy.sql.expression import and_
from sqlalchemy.sql.sqltypes import DateTime

from flaggery.exceptions import BucketNotFound, SubjectExists, NoBuckets, ValidationError, FeatureExists, \
    FeatureNotFound, VariantExists, VariantNotFound, RolloutExists, RolloutNotFound, InvalidRolloutProportion

Base = declarative_base()

BucketRollout = Table(
    'bucket_rollouts', Base.metadata,
    Column('bucket_id', Integer, ForeignKey('buckets.id')),
    Column('rollout_id', Integer, ForeignKey('rollouts.id'))
)

BucketTest = Table(
    'bucket_tests', Base.metadata,
    Column('bucket_id', Integer, ForeignKey('buckets.id')),
    Column('group_id', Integer),
    Column('test_id', Integer),
    ForeignKeyConstraint(['group_id', 'test_id'], ['abtest_groups.id', 'abtest_groups.test_id']),
    UniqueConstraint('bucket_id', 'test_id', name='_bucket_has_only_one_group_in_each_test', info={'FOO': 'BAR'}),
)

SubjectGroup = Table(
    'subject_groups', Base.metadata,
    Column('subject_id', Integer, ForeignKey('subjects.id')),
    Column('group_id', Integer, ForeignKey('groups.id')),
)

GroupOverrides = Table(
    'group_overrides', Base.metadata,
    Column('group_id', Integer, ForeignKey('groups.id')),
    Column('feature_id', Integer),
    Column('variant_id', Integer),
    ForeignKeyConstraint(['feature_id', 'variant_id'], ['variants.feature_id', 'variants.id']),
    UniqueConstraint('group_id', 'feature_id', name='_group_override_feature_unique'),
)

AbTestGroupOverrides = Table(
    'abtest_group_overrides', Base.metadata,
    Column('group_id', Integer, ForeignKey("abtest_groups.id")),
    Column('feature_id', Integer, nullable=False),
    Column('variant_id', Integer, nullable=False),
    ForeignKeyConstraint(['feature_id', 'variant_id'], ['variants.feature_id', 'variants.id']),
    UniqueConstraint('group_id', 'feature_id', name='_test_group_unique_feature_override'),
)


class Subject(Base):
    __tablename__ = 'subjects'
    id = Column(Integer, primary_key=True, unique=True)
    weight = Column(Integer, nullable=False, default=1)
    bucket_id = Column(Integer, ForeignKey('buckets.id'), nullable=False)
    bucket = relationship("Bucket", back_populates="subjects")
    groups = relationship("Group", secondary=SubjectGroup, back_populates='subjects')

    @validates("weight")
    def validate_weight(self, key, value):
        if value < 1:
            raise ValidationError("Weight must be at least 1")
        return value


class Bucket(Base):
    __tablename__ = 'buckets'
    id = Column(Integer, primary_key=True, autoincrement=True, unique=True)
    rollouts = relationship("Rollout", secondary=BucketRollout, back_populates='buckets')
    abgroups = relationship("AbTestGroup", secondary=BucketTest, back_populates='buckets')
    subjects = relationship("Subject", back_populates="bucket")

    @hybrid_property
    def weight(self) -> int:
        return sum([s.weight for s in self.subjects])

    @weight.inplace.expression
    def _weight_expr(self):
        return select(func.sum(Subject.weight).filter(Subject.bucket_id == Bucket.id)).scalar_subquery()

    @property
    def flag_map(self):
        pass


class Feature(Base):
    __tablename__ = 'features'
    id = Column(Integer, primary_key=True, autoincrement=True, unique=True)
    name = Column(String, unique=True, nullable=False)
    variants = relationship("Variant", back_populates="feature")


class Variant(Base):
    __tablename__ = 'variants'
    id = Column(Integer, primary_key=True, autoincrement=True, unique=True)
    name = Column(String, nullable=False)
    feature_id = Column(Integer, ForeignKey('features.id'), nullable=False)
    feature = relationship("Feature", back_populates="variants")
    disable = Column(Boolean, default=False, nullable=False)
    test_groups = relationship("AbTestGroup", uselist=True, secondary=AbTestGroupOverrides, viewonly=True)
    __table_args__ = (
        UniqueConstraint('feature_id', 'name', name='_feature_variant_unique'),
        UniqueConstraint('id', 'feature_id', name='_feature_variant_unique_ids'),
    )

    @validates("name")
    def validate_name(self, _, value):
        if self.disable:
            assert value == '__DISABLE__'
        else:
            assert value != '__DISABLE__', f"Variant name is reserved: {value}"
        return value

    @validates('feature_id')
    def validate_feature_id(self, key, value):
        if self.feature_id and self.feature_id != value:
            raise ValidationError("Parent feature of variant cannot be changed")
        return value

    @validates('disable')
    def validate_disable(self, key, value):
        if self.disable and not value:
            raise ValidationError(
                f"Cannot turn disabling variant of feature '{self.feature.name}' "
                "into a non-disabling variant"
            )
        if not self.disable and value:
            raise ValidationError(
                f"Cannot turn non-disabling variant '{self.name}' of feature '{self.feature.name}' "
                "into a disabling variant"
            )
        return value


class Rollout(Base):
    __tablename__ = 'rollouts'
    id = Column(Integer, primary_key=True, autoincrement=True, unique=True)
    feature_id = Column(Integer, ForeignKey('features.id'), unique=True, nullable=False)
    feature = relationship("Feature", viewonly=True)
    variant_id = Column(Integer, nullable=False)
    variant = relationship("Variant")
    proportion = Column(Float, nullable=False, default=0.0)
    buckets = relationship("Bucket", secondary=BucketRollout, back_populates='rollouts')
    __table_args__ = (
        ForeignKeyConstraint(['feature_id', 'variant_id'], ['variants.feature_id', 'variants.id']),
        UniqueConstraint('feature_id', name="_only_one_rollout_per_feature")
    )

    @validates("proportion")
    def validate_proportion(self, _, value):
        if not (0.0 <= value <= 1.0):
            raise InvalidRolloutProportion.range(value)
        elif self.proportion == value:
            raise InvalidRolloutProportion.equal(value, self.feature.name)
        elif 100 * value % 5 != 0.0:
            raise InvalidRolloutProportion.precision(value)
        else:
            return value

    @property
    def weight(self) -> int:
        return sum([b.weight for b in self.buckets])

    @property
    def variant_map(self) -> Dict[Feature, Variant]:
        return {self.variant.feature: self.variant}


class Group(Base):
    __tablename__ = 'groups'
    id = Column(Integer, primary_key=True, autoincrement=True, unique=True)
    name = Column(String, unique=True, nullable=False)
    subjects = relationship("Subject", secondary=SubjectGroup, back_populates='groups')
    variants = relationship("Variant", secondary=GroupOverrides)

    @property
    def variant_map(self) -> Dict[Feature, Variant]:
        return {variant.feature: variant for variant in self.variants}


class AbTestGroup(Base):
    __tablename__ = 'abtest_groups'
    id = Column(Integer, primary_key=True, autoincrement=True, unique=True)
    name = Column(String, nullable=False)
    test_id = Column(Integer, ForeignKey('abtests.id'), nullable=False)
    test = relationship("AbTest", back_populates='groups')
    variants = relationship("Variant", secondary=AbTestGroupOverrides)
    buckets = relationship("Bucket", secondary=BucketTest, back_populates='abgroups')

    __table_args__ = (
        UniqueConstraint('test_id', 'name', name='_group_name_in_test_unique'),
        UniqueConstraint('id', 'test_id', name='_test_group_unique_ids'),
    )


class AbTest(Base):
    __tablename__ = 'abtests'
    id = Column(Integer, primary_key=True, autoincrement=True, unique=True)
    name = Column(String, unique=True, nullable=False)
    groups = relationship("AbTestGroup", back_populates='test')
    start = Column(DateTime, nullable=False)
    end = Column(DateTime, nullable=False)

    @validates("end")
    def validate_end(self, _, end):
        assert end > self.start, "End date must be after the start date"
        return end

    @hybrid_property
    def live(self):
        return self.start <= datetime.now() <= self.end

    @hybrid_method
    def overlaps(self, other):
        return self.start <= other.end and other.start <= self.end

    @classmethod
    @live.inplace.expression
    def _live_expr(cls):
        return select(and_(
            cls.start <= func.now(),
            func.now() <= cls.end
        )).scalar_subquery()

    @classmethod
    @overlaps.inplace.expression
    def _overlaps_expr(cls, other):
        expr = text("start <= :end AND :start <= end FROM abtests").params(start=other.start, end=other.end)
        return select(expr).scalar_subquery()


# @event.listens_for(Session, 'before_commit', named='prevent_parallel_tests_of_same_feature')
# def prevent_parallel_tests_of_same_feature(session):
#     for instance in session.new.union(session.dirty):
#         if instance.__tablename__ != 'abtest_groups':
#             continue
#         group = instance
#         for variant in group.variants:
#             print(f"group {group.name} of test {group.test_id}, var {variant.name} of feat {variant.feature_id}")
#             other_groups = session.query(AbTestGroupOverrides) \
#                 .filter(AbTestGroupOverrides.columns.variant_id == variant.id) \
#                 .all()
#             for other_group in other_groups:
#                 print(f"\tother group {other_group.id} of test {group.test_id}")
#                 if group.test_id == other_group.test_id:
#                     print("\t\tsame test")
#                     continue
#                 print("\t\tnot the same")
#                 other_test = session.query(AbTest).filter(AbTest.id == other_group.test_id).first()
#                 #feature = session.query(Feature).filter(Feature.id == variant.feature_id).first()
#                 if group.test.overlaps(other_group.test):
#                     raise ValidationError(
#                         f"Feature '{variant.feature_id}' is already used in group '{other_group.name}' "
#                         f"of AB-test '{other_test.name}' with some overlap of dates"
#                     )


class Flaggery:

    def __init__(self, engine: Engine):
        self.engine = engine
        self.Session = sessionmaker(engine)

    def add_subject(self, sub_id: int, weight: int) -> int:
        try:
            with self.Session.begin() as session:
                buk = session.query(Bucket).order_by(Bucket.weight).first()
                if buk:
                    sub = Subject(id=sub_id, weight=weight, bucket_id=buk.id)
                    session.add(sub)
                    return buk.id
                else:
                    raise NoBuckets("Please increase buckets before adding new subjects")
        except IntegrityError:
            raise SubjectExists(sub_id)

    def get_bucket_weight(self, buk_id: int) -> int:
        with self.Session.begin() as session:
            if buk := session.query(Bucket).filter(Bucket.id == buk_id).first():
                return buk.weight
            else:
                raise BucketNotFound(buk_id)

    def increase_buckets(self, amount: int = 2) -> List[int]:
        if amount % 2 != 0:
            raise ValidationError("Buckets must be increased in even amounts")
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
            raise FeatureExists(name)

    def add_variant(self, variant_name: str, feature_name: str):
        try:
            with self.Session.begin() as session:
                if feat := session.query(Feature).filter(Feature.name == feature_name).first():
                    var = Variant(name=variant_name, feature_id=feat.id)
                    session.add(var)
                else:
                    raise FeatureNotFound(feature_name)
        except IntegrityError:
            raise VariantExists(f"Feature '{feature_name}' already has a variant named '{variant_name}'")

    def list_feature_variants(self, feature_name: str) -> List[str]:
        with self.Session.begin() as session:
            if feat := session.query(Feature).filter(Feature.name == feature_name).first():
                return [v.name for v in feat.variants]
            else:
                raise FeatureNotFound(feature_name)

    def list_features(self) -> List[str]:
        with self.Session.begin() as session:
            return [f.name for f in session.query(Feature).all()]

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
                        raise VariantNotFound(f"No variant named '{variant_name}' for feature '{feature_name}'")
                    else:
                        raise FeatureNotFound(feature_name)
        except IntegrityError:
            raise RolloutExists(f"A rollout of feature '{feature_name}' already exists")

    @contextmanager
    def get_rollout(self, feature_name: str) -> Rollout:
        with self.Session.begin() as session:
            if roll := session.query(Rollout).filter(Rollout.feature.has(name=feature_name)).first():
                yield roll
            else:
                raise RolloutNotFound(feature_name)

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
                    raise RolloutNotFound(feature_name)
                else:
                    raise FeatureNotFound(feature_name)

# TODO: do not allow test on feature there is a partial rollout (neither 0 nor 100) (allow with force)
# TODO: do not allow rollout to become partial if feature is under test (allow with force)
# TODO: let abtest be paused
