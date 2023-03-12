from fastapi import APIRouter, Depends
from starlette import status

from flaggery.api import models
from flaggery.api.common import admin_route
from flaggery.api.dependencies import get_flaggery
from flaggery.api.settings import Settings
from flaggery.core import Flaggery

config = Settings()

router = APIRouter(prefix="/v1", tags=["v1"])


@admin_route(router)
@router.put("/buckets", response_model=models.IncreaseBucketsResponse, status_code=status.HTTP_200_OK)
def increase_buckets(amount: int, flaggery: Flaggery = Depends(get_flaggery)):
    ids = flaggery.increase_buckets(amount)
    return models.IncreaseBucketsResponse(bucket_ids=ids)


@admin_route(router)
@router.post("/subjects/{sub_id}", response_model=models.AddSubjectResponse, status_code=status.HTTP_201_CREATED)
def add_subject(sub_id: int, weight: int, flaggery: Flaggery = Depends(get_flaggery)):
    buck_id = flaggery.add_subject(sub_id, weight)
    return models.AddSubjectResponse(
        subject_id=sub_id,
        weight=weight,
        bucket_id=buck_id
    )


@admin_route(router)
@router.post("/features/{name}", response_model=models.Ok, status_code=status.HTTP_201_CREATED)
def add_feature(name: str, flaggery: Flaggery = Depends(get_flaggery)):
    flaggery.add_feature(name)
    return models.Ok()


@admin_route(router)
@router.post("/features/{feature_name}/disabling_variant", response_model=models.Ok, status_code=status.HTTP_201_CREATED)
def add_disabling_variant(feature_name: str, make_default: bool = False, flaggery: Flaggery = Depends(get_flaggery)):
    flaggery.add_disabling_variant(feature_name, make_default=make_default)
    return models.Ok()


@admin_route(router)
@router.post(
    "/features/{feature_name}/variants/{variant_name}",
    response_model=models.Ok, status_code=status.HTTP_201_CREATED
)
def add_variant(
    feature_name: str,
    variant_name: str,
    make_default: bool = False,
    flaggery: Flaggery = Depends(get_flaggery)
):
    flaggery.add_variant(variant_name, feature_name, make_default=make_default)
    return models.Ok()


@admin_route(router)
@router.get("/features/{feature_name}", response_model=models.GetFeatureResponse, status_code=status.HTTP_200_OK)
def get_feature(feature_name: str, flaggery: Flaggery = Depends(get_flaggery)):
    with flaggery.get_feature(feature_name) as feat:
        response = models.GetFeatureResponse(feature_name=feat.name, variants=[v.name for v in feat.variants])
        if feat.default_variant:
            response.default_variant = feat.default_variant.name
        return response


@admin_route(router)
@router.get("/features", response_model=models.GetFeaturesResponse, status_code=status.HTTP_200_OK)
def get_features(flaggery: Flaggery = Depends(get_flaggery)):
    return models.GetFeaturesResponse(features=flaggery.list_features())


@admin_route(router)
@router.put(
    "/features/{feature_name}/default_variant/{variant_name}",
    response_model=models.Ok, status_code=status.HTTP_200_OK
)
def set_default_variant(feature_name: str, variant_name: str, flaggery: Flaggery = Depends(get_flaggery)):
    flaggery.set_default_feature_variant(feature_name, variant_name)
    return models.Ok()


@admin_route(router)
@router.post("/rollout", response_model=models.Ok, status_code=status.HTTP_200_OK)
def add_rollout(feature: str, variant: str, flaggery: Flaggery = Depends(get_flaggery)):
    flaggery.add_rollout(variant, feature)
    return models.Ok()


@admin_route(router)
@router.get("/rollout", response_model=models.GetRolloutResponse, status_code=status.HTTP_200_OK)
def get_rollout(feature: str, flaggery: Flaggery = Depends(get_flaggery)):
    with flaggery.get_rollout(feature) as roll:
        return models.GetRolloutResponse(
            feature=roll.feature.name,
            variant=roll.variant.name,
            proportion=roll.proportion,
            effective_weight=roll.weight,
            buckets=[b.id for b in roll.buckets]
        )


@admin_route(router)
@router.put("/rollout", response_model=models.Ok, status_code=status.HTTP_200_OK)
def set_rollout_proportion(feature: str, proportion: float, flaggery: Flaggery = Depends(get_flaggery)):
    flaggery.set_rollout_proportion(feature, proportion)
    return models.Ok()
